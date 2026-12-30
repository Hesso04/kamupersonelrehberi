/* ==========================================================================
   KAMU PERSONEL REHBERİ — WEBCODECS FASTSTART ISO-BMFF MP4 EXPORTER (v1.1.0)
   Standart, parçalanmamış (non-fragmented, ZERO moof) FastStart MP4 üretici:
   ftyp -> moov -> mdat • H.264 (AVC) + AAC-LC (mp4a.40.2) / Opus fallback
   OfflineAudioContext ile deterministik ses + müzik (auto-duck) + SFX miksi
   Asenkron drawFrame (video klip seek) desteği dahil
   ========================================================================== */
(function (root) {
  "use strict";

  const VERSION = "1.1.0";
  const VIDEO_CODECS = [
    "avc1.4d002a", // Main Profile Level 4.2 (Android/iOS/YouTube en geniş destek)
    "avc1.64002a", // High Profile Level 4.2
    "avc1.42002a", // Constrained Baseline Level 4.2
    "avc1.4d0028", // Main Profile Level 4.0
    "avc1.640028", // High Profile Level 4.0
    "avc1.420028"  // Constrained Baseline Level 4.0
  ];

  const AUDIO_CANDIDATES = [
    { codec: "mp4a.40.2", muxerCodec: "aac", sampleRate: 48000, numberOfChannels: 2, bitrate: 128000 },
    { codec: "mp4a.40.2", muxerCodec: "aac", sampleRate: 44100, numberOfChannels: 2, bitrate: 128000 },
    { codec: "opus", muxerCodec: "opus", sampleRate: 48000, numberOfChannels: 2, bitrate: 128000 }
  ];

  function isSupported() {
    return Boolean(
      typeof VideoEncoder === "function" &&
      typeof VideoFrame === "function" &&
      root.Mp4Muxer &&
      typeof root.Mp4Muxer.Muxer === "function" &&
      typeof root.Mp4Muxer.ArrayBufferTarget === "function"
    );
  }

  async function pickVideoConfig(width, height, fps, bitrate, forceSoftware = false) {
    if (typeof VideoEncoder !== "function" || typeof VideoEncoder.isConfigSupported !== "function") {
      return null;
    }
    const accelOrder = forceSoftware
      ? ["prefer-software", "no-preference"]
      : ["prefer-hardware", "no-preference", "prefer-software"];

    for (const accel of accelOrder) {
      for (const codec of VIDEO_CODECS) {
        const cfg = {
          codec,
          width,
          height,
          bitrate,
          framerate: fps,
          hardwareAcceleration: accel,
          avc: { format: "avc" }
        };
        try {
          const res = await VideoEncoder.isConfigSupported(cfg);
          if (res && res.supported) {
            const picked = Object.assign({}, res.config || cfg);
            // mp4-muxer mutlaka AVCC (length-prefixed) formatı bekler.
            picked.avc = { format: "avc" };
            return { config: picked, codec, accel };
          }
        } catch (_) {}
      }
    }
    return null;
  }

  async function pickAudioConfig() {
    if (
      typeof AudioEncoder !== "function" ||
      typeof AudioEncoder.isConfigSupported !== "function" ||
      typeof AudioData !== "function"
    ) {
      return null;
    }
    for (const cand of AUDIO_CANDIDATES) {
      const cfg = {
        codec: cand.codec,
        sampleRate: cand.sampleRate,
        numberOfChannels: cand.numberOfChannels,
        bitrate: cand.bitrate
      };
      try {
        const res = await AudioEncoder.isConfigSupported(cfg);
        if (res && res.supported) {
          return {
            config: res.config || cfg,
            codec: cand.codec,
            muxerCodec: cand.muxerCodec,
            sampleRate: cand.sampleRate,
            channels: cand.numberOfChannels
          };
        }
      } catch (_) {}
    }
    return null;
  }

  async function _fetchDecodeAudio(offCtx, url) {
    if (!offCtx || !url) return null;
    try {
      const resp = await fetch(url);
      if (!resp.ok) return null;
      const ab = await resp.arrayBuffer();
      if (!ab || ab.byteLength === 0) return null;
      return await offCtx.decodeAudioData(ab.slice(0));
    } catch (err) {
      console.debug("WebCodecs offline ses çözülemedi:", url, err);
      return null;
    }
  }

  async function renderOfflineAudioMix(durationSec, sampleRate, opts = {}) {
    const OAC = root.OfflineAudioContext || root.webkitOfflineAudioContext;
    if (!OAC) return null;
    const dur = Math.max(1, Number(durationSec) || 12);
    const sr = Number(sampleRate) || 48000;
    const totalSamples = Math.max(1, Math.ceil(dur * sr));
    let offCtx = null;
    try {
      offCtx = new OAC(2, totalSamples, sr);
    } catch (err) {
      console.debug("OfflineAudioContext oluşturulamadı:", err);
      return null;
    }

    const [voiceBuf, musicBuf] = await Promise.all([
      opts.voiceAudioUrl ? _fetchDecodeAudio(offCtx, opts.voiceAudioUrl) : Promise.resolve(null),
      opts.musicUrl ? _fetchDecodeAudio(offCtx, opts.musicUrl) : Promise.resolve(null)
    ]);

    const comp = offCtx.createDynamicsCompressor();
    comp.threshold.value = -14;
    comp.knee.value = 18;
    comp.ratio.value = 3;
    comp.attack.value = 0.006;
    comp.release.value = 0.16;
    comp.connect(offCtx.destination);

    const voiceDelaySec = typeof opts.voiceDelaySec === "number" ? opts.voiceDelaySec : 0.40;
    const voiceGainVal = typeof opts.voiceGain === "number" ? opts.voiceGain : 1.05;

    if (voiceBuf) {
      const vGain = offCtx.createGain();
      vGain.gain.value = voiceGainVal;
      const vSrc = offCtx.createBufferSource();
      vSrc.buffer = voiceBuf;
      vSrc.connect(vGain);
      vGain.connect(comp);
      vSrc.start(Math.max(0, voiceDelaySec));
    }

    if (musicBuf) {
      const baseVol = Math.max(0.05, Math.min(0.55, Number(opts.musicVolume) || 0.14));
      const duckVol = Math.max(0.025, baseVol * 0.34);
      const mGain = offCtx.createGain();
      mGain.gain.setValueAtTime(0.001, 0);
      mGain.gain.linearRampToValueAtTime(baseVol, Math.min(dur * 0.25, 0.42));

      const voiceDur = voiceBuf ? (voiceBuf.duration || 0) : 0;
      if (voiceDur > 0.2) {
        const duckStart = Math.min(dur - 0.5, voiceDelaySec + 0.06);
        const duckEnd = Math.min(dur - 0.9, duckStart + voiceDur);
        if (duckEnd > duckStart + 0.05) {
          mGain.gain.linearRampToValueAtTime(duckVol, duckStart);
          mGain.gain.setValueAtTime(duckVol, duckEnd);
          mGain.gain.linearRampToValueAtTime(baseVol, Math.min(dur - 0.25, duckEnd + 0.50));
        }
      }

      const fadeStart = Math.max(0.8, dur - 1.4);
      mGain.gain.setValueAtTime(baseVol, fadeStart);
      mGain.gain.linearRampToValueAtTime(0.001, dur);

      const mSrc = offCtx.createBufferSource();
      mSrc.buffer = musicBuf;
      mSrc.loop = true;
      mSrc.connect(mGain);
      mGain.connect(comp);
      mSrc.start(0);
    }

    if (typeof opts.onScheduleSfx === "function") {
      try {
        opts.onScheduleSfx(offCtx, comp, 0, dur);
      } catch (sfxErr) {
        console.debug("Offline SFX zamanlama hatası:", sfxErr);
      }
    }

    try {
      return await offCtx.startRendering();
    } catch (renderErr) {
      console.debug("OfflineAudioContext render hatası:", renderErr);
      return null;
    }
  }

  function _waitQueueDrain(encoder, maxQueue) {
    if (!encoder || encoder.state !== "configured" || encoder.encodeQueueSize < maxQueue) {
      return Promise.resolve();
    }
    return new Promise((resolve) => {
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        clearTimeout(tm);
        try { encoder.removeEventListener("dequeue", done); } catch (_) {}
        resolve();
      };
      const tm = setTimeout(done, 16);
      try {
        encoder.addEventListener("dequeue", done, { once: true });
      } catch (_) {
        // Fallback: timer resolves
      }
    });
  }

  async function _waitFontsReady() {
    if (typeof document === "undefined" || !document.fonts || !document.fonts.ready) return;
    await Promise.race([
      document.fonts.ready.catch(() => {}),
      new Promise((resolve) => setTimeout(resolve, 1500))
    ]);
  }

  function _safeCloseEncoder(enc) {
    if (!enc) return;
    try {
      if (enc.state !== "closed") enc.close();
    } catch (_) {}
  }

  async function _encodeAudioBuffer(audioEncoder, renderedAudio, sr, signal, onErr) {
    const ch0 = renderedAudio.getChannelData(0);
    const ch1 = renderedAudio.numberOfChannels > 1 ? renderedAudio.getChannelData(1) : ch0;
    const totalFrames = renderedAudio.length;
    const chunkSize = 1024;

    for (let offset = 0; offset < totalFrames; offset += chunkSize) {
      if (signal && signal.aborted) return false;
      if (onErr()) throw onErr();

      await _waitQueueDrain(audioEncoder, 8);
      if (onErr()) throw onErr();

      const frames = Math.min(chunkSize, totalFrames - offset);
      const planar = new Float32Array(frames * 2);
      planar.set(ch0.subarray(offset, offset + frames), 0);
      planar.set(ch1.subarray(offset, offset + frames), frames);

      const timestamp = Math.round((offset / sr) * 1000000);
      const audioData = new AudioData({
        format: "f32-planar",
        sampleRate: sr,
        numberOfFrames: frames,
        numberOfChannels: 2,
        timestamp,
        data: planar
      });
      try {
        audioEncoder.encode(audioData);
      } finally {
        try { audioData.close(); } catch (_) {}
      }
    }
    return true;
  }

  async function encodeToMp4(opts) {
    if (!isSupported()) {
      throw new Error("Tarayıcınız WebCodecs MP4 motorunu desteklemiyor.");
    }
    if (!opts || typeof opts.drawFrame !== "function") {
      throw new Error("drawFrame fonksiyonu zorunludur.");
    }

    const width = Number(opts.width) || 1080;
    const height = Number(opts.height) || 1920;
    const fps = Number(opts.fps) || 30;
    const dur = Math.max(1, Number(opts.durationSec) || 20);
    const bitrate = Number(opts.bitrate) || 4500000;
    const totalFrames = Math.round(dur * fps);
    const signal = opts.signal || null;
    const emitProgress = typeof opts.onProgress === "function" ? opts.onProgress : () => {};

    await _waitFontsReady();
    if (signal && signal.aborted) return { cancelled: true, ext: "mp4", sizeBytes: 0 };

    const audioCfg = await pickAudioConfig();
    emitProgress(2, 0, dur, "audio");
    const renderedAudio = audioCfg ? await renderOfflineAudioMix(dur, audioCfg.sampleRate, opts) : null;
    if (signal && signal.aborted) return { cancelled: true, ext: "mp4", sizeBytes: 0 };
    emitProgress(10, 0, dur, "audio");

    async function _runPass(videoCfg) {
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d", { alpha: false });
      if (!ctx) throw new Error("Canvas 2D bağlamı oluşturulamadı.");

      const useAudio = Boolean(audioCfg && renderedAudio);
      const target = new root.Mp4Muxer.ArrayBufferTarget();
      const muxerOpts = {
        target,
        video: { codec: "avc", width, height },
        fastStart: "in-memory",
        firstTimestampBehavior: "offset"
      };
      if (useAudio) {
        muxerOpts.audio = {
          codec: audioCfg.muxerCodec,
          numberOfChannels: audioCfg.channels,
          sampleRate: audioCfg.sampleRate
        };
      }
      const muxer = new root.Mp4Muxer.Muxer(muxerOpts);

      let videoEncoder = null;
      let audioEncoder = null;
      let encoderErr = null;
      let audioErr = null;
      let videoChunkCount = 0;
      let audioChunkCount = 0;

      try {
        videoEncoder = new VideoEncoder({
          output: (chunk, meta) => {
            videoChunkCount++;
            try {
              muxer.addVideoChunk(chunk, meta);
            } catch (muxErr) {
              encoderErr = encoderErr || muxErr;
            }
          },
          error: (e) => {
            encoderErr = encoderErr || e;
          }
        });
        videoEncoder.configure(videoCfg.config);

        if (useAudio) {
          audioEncoder = new AudioEncoder({
            output: (chunk, meta) => {
              audioChunkCount++;
              try {
                muxer.addAudioChunk(chunk, meta);
              } catch (muxErr) {
                audioErr = audioErr || muxErr;
              }
            },
            error: (e) => {
              audioErr = audioErr || e;
            }
          });
          audioEncoder.configure(audioCfg.config);

          const audioOk = await _encodeAudioBuffer(
            audioEncoder,
            renderedAudio,
            audioCfg.sampleRate,
            signal,
            () => audioErr
          );
          if (!audioOk) {
            return { cancelled: true, ext: "mp4", sizeBytes: 0 };
          }
          await audioEncoder.flush();
          _safeCloseEncoder(audioEncoder);
          audioEncoder = null;
          if (audioErr) throw audioErr;
        }

        let lastYield = performance.now();
        for (let i = 0; i < totalFrames; i++) {
          if (signal && signal.aborted) {
            return { cancelled: true, ext: "mp4", sizeBytes: 0 };
          }
          if (encoderErr) throw encoderErr;

          // Android/Samsung MediaCodec yüzey havuzu taşmasını önlemek için sıkı backpressure.
          await _waitQueueDrain(videoEncoder, 5);
          if (encoderErr) throw encoderErr;

          const tSec = i / fps;
          await opts.drawFrame(ctx, tSec);

          const ts = Math.round((i * 1000000) / fps);
          const nextTs = Math.round(((i + 1) * 1000000) / fps);
          const frameDur = Math.max(1, nextTs - ts);

          const vf = new VideoFrame(canvas, { timestamp: ts, duration: frameDur });
          try {
            videoEncoder.encode(vf, { keyFrame: i % (fps * 2) === 0 });
          } finally {
            try { vf.close(); } catch (_) {}
          }

          if (i % 3 === 0 || i === totalFrames - 1 || (performance.now() - lastYield) >= 24) {
            const pct = Math.min(95, 12 + Math.round(((i + 1) / totalFrames) * 83));
            emitProgress(pct, Math.min(dur, (i + 1) / fps), dur, "encode");
            await new Promise((resolve) => setTimeout(resolve, 0));
            lastYield = performance.now();
          }
        }

        emitProgress(96, dur, dur, "mux");
        await videoEncoder.flush();
        _safeCloseEncoder(videoEncoder);
        videoEncoder = null;

        if (encoderErr) throw encoderErr;
        if (videoChunkCount < Math.floor(totalFrames * 0.8)) {
          throw new Error("Eksik video karesi üretildi: " + videoChunkCount);
        }

        muxer.finalize();
        const blob = new Blob([target.buffer], { type: "video/mp4" });
        return {
          cancelled: false,
          blob,
          ext: "mp4",
          mimeType: "video/mp4",
          engine: "webcodecs",
          videoCodec: videoCfg.codec,
          videoAccel: videoCfg.accel,
          audioCodec: useAudio ? audioCfg.codec : "none",
          fastStart: true,
          sizeBytes: blob.size,
          durationSec: dur,
          width,
          height,
          frameCount: totalFrames,
          videoChunkCount,
          audioChunkCount
        };
      } finally {
        _safeCloseEncoder(audioEncoder);
        _safeCloseEncoder(videoEncoder);
      }
    }

    const primaryCfg = await pickVideoConfig(width, height, fps, bitrate, false);
    if (!primaryCfg) {
      throw new Error("Desteklenen H.264 WebCodecs profili bulunamadı.");
    }

    try {
      return await _runPass(primaryCfg);
    } catch (err) {
      if (signal && signal.aborted) {
        return { cancelled: true, ext: "mp4", sizeBytes: 0 };
      }
      if (primaryCfg.accel !== "prefer-software") {
        const swCfg = await pickVideoConfig(width, height, fps, bitrate, true);
        if (swCfg) {
          console.warn("Donanım H.264 WebCodecs başarısız, yazılım kodlamasıyla tekrar deneniyor:", err);
          return await _runPass(swCfg);
        }
      }
      throw err;
    }
  }

  root.KPRMp4Exporter = {
    version: VERSION,
    isSupported,
    pickVideoConfig,
    pickAudioConfig,
    renderOfflineAudioMix,
    encodeToMp4
  };
})(window);
