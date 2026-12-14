"""
Kamu Personel Rehberi — 16 Adet Kapsamlı, %100 Özgün Zamansız (Evergreen) Rehber Makalesi
Her rehber gerçek mevzuata (657 DMK, 4/B Esasları, 7433 & 7315 sayılı Kanunlar, 399 KHK,
375 KHK, 4857 İş Kanunu, ÖSYM Nitelik Kılavuzu) dayalı olarak karşılaştırma tabloları, somut
aday senaryoları, iç bağlantılar ve SSS (FAQPage JSON-LD) bloklarıyla hazırlanmıştır.
"""

from typing import List, Dict, Any

GUIDES: List[Dict[str, Any]] = [
    {
        "slug": "2026-kpss-4b-sozlesmeli-personel-alim-sartlari",
        "title": "2026 KPSS 4/B Sözleşmeli Personel Alım Şartları ve Başvuru Rehberi",
        "category": "REHBER",
        "category_label": "Sözleşmeli İstihdam",
        "date": "2026-12-10",
        "date_formatted": "10 Aralık 2026",
        "meta_description": "657 sayılı Kanun 4/B maddesi kapsamında sözleşmeli personel alım şartları, 1 yıl bekleme kuralı, 3+1 kadroya geçiş, KPSS puan türleri ve başvuru süreci.",
        "excerpt": "Bakanlıklar, üniversiteler ve kamu kurumlarının 4/B sözleşmeli personel ilanlarında aranan genel şartlar, 1 yıl sözleşme feshi yasağı, 3+1 kadro takvimi ve pratik başvuru adımları.",
        "body_html": """
<p>Türkiye Cumhuriyeti kamu kurum ve kuruluşlarında personel istihdamının en geniş hacimli kanallarından birini <strong>657 sayılı Devlet Memurları Kanunu’nun 4/B maddesi</strong> kapsamındaki sözleşmeli personel alımları oluşturmaktadır. Sağlık Bakanlığı, Adalet Bakanlığı, Gençlik ve Spor Bakanlığı, Tarım ve Orman Bakanlığı, İçişleri Bakanlığı ve 120’yi aşkın devlet üniversitesi yıl boyunca binlerce kadro için 4/B sözleşmeli personel alım ilanı yayımlamaktadır.</p>

<div class="callout-box">
  <div class="callout-box-title">Özet Kontrol Noktası (Başvuru Öncesi 4 Temel Kural)</div>
  <ul>
    <li>4/B alımlarının büyük çoğunluğu <strong>KPSS (B) grubu puan üstünlüğü</strong> ile mülakatsız yapılır; bazı özel görevlerde (zabıt katibi, İKM, KYK yurt yönetimi) ek uygulama veya sözlü sınav bulunur.</li>
    <li>Lisans mezunları için <strong>KPSS P3</strong>, Ön Lisans mezunları için <strong>KPSS P93</strong>, Ortaöğretim (Lise) mezunları için <strong>KPSS P94</strong> puan türü esas alınır.</li>
    <li>Sözleşmesini tek taraflı fesheden personel, yönetmelikteki istisnalar hariç <strong>1 yıl süreyle</strong> başka bir 4/B pozisyonuna atanamaz.</li>
    <li>7433 sayılı Kanun uyarınca aynı kurumda <strong>3 yıl fiilen görev yapan</strong> 4/B’liler talepleri halinde <strong>657 4/A memur kadrosuna</strong> atanır.</li>
  </ul>
</div>

<h2>1. 4/B Sözleşmeli Personel Olmanın Yasal ve Genel Şartları</h2>
<p>06.06.1978 tarihli ve 7/15754 sayılı Bakanlar Kurulu Kararı ile yürürlüğe konulan <em>Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar</em> ve 657 sayılı Kanun’un 48. maddesi uyarınca tüm adaylarda aşağıdaki temel koşullar aranır:</p>
<ul>
  <li><strong>Türkiye Cumhuriyeti vatandaşı olmak</strong> ve kamu haklarından mahrum bulunmamak.</li>
  <li><strong>Yaş şartı:</strong> Başvuru tarihi itibarıyla 18 yaşını tamamlamış olmak. İnfaz ve Koruma Memuru, koruma-güvenlik veya şoför gibi bazı unvanlarda ilan tarihinde 30 veya 35 yaşını doldurmamış olma şartı ayrıca getirilebilir.</li>
  <li><strong>Askerlik durumu:</strong> Erkek adaylar için askerlikle ilişiği bulunmamak (fiilen yapmış, muaf veya son başvuru tarihi itibarıyla tecilli olmak).</li>
  <li><strong>Sağlık şartı:</strong> Görevini devamlı yapmasına engel olabilecek akıl hastalığı veya bedensel engeli bulunmamak; koruma-güvenlik veya sağlık pozisyonlarında tam teşekküllü hastaneden heyet raporu istenir.</li>
  <li><strong>Emeklilik kısıtı:</strong> Herhangi bir Sosyal Güvenlik Kurumundan (SGK) emeklilik veya yaşlılık aylığı almıyor olmak.</li>
  <li><strong>Güvenlik ve arşiv araştırması:</strong> 7315 sayılı Kanun kapsamında yapılan arşiv araştırmasının (kritik kurumlarda güvenlik soruşturmasının) olumlu sonuçlanması. Detaylar için <a href="/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/">Güvenlik Soruşturması Rehberi</a>’ni inceleyebilirsiniz.</li>
</ul>

<h2>2. Kritik Kural: 4/B 1 Yıl Bekleme (Fesih) Kısıtı ve İstisnaları</h2>
<p>Adayların tercih döneminde en sık hak kaybı yaşadığı başlık <strong>bir yıllık yeniden istihdam yasağıdır</strong>. Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar’ın Ek 1. maddesine göre; herhangi bir kamu kurumunda 4/B sözleşmeli personel olarak çalışırken kurumun hizmet sözleşmesini feshetmesi veya adayın kendi isteğiyle sözleşmeyi tek taraflı feshetmesi halinde, <strong>fesih tarihinden itibaren 1 yıl geçmedikçe</strong> kamu kurum ve kuruluşlarının 4/B pozisyonlarına yeniden atanamaz.</p>
<p>Bununla birlikte mevzuatta adaylara önemli hareket alanı tanıyan <strong>dört istisna</strong> mevcuttur:</p>
<ol>
  <li><strong>Unvan Değişikliği İstisnası:</strong> Öğrenim durumu itibarıyla ihraz edilen ve halihazırda çalışılan pozisyondan farklı veya daha üst bir mesleki unvana (örneğin lise mezunu destek personeliyken lisans mühendis, avukat, hemşire, öğretmen veya ön lisans tekniker pozisyonuna) atanacak olanlar 1 yıl bekleme cezasına takılmaz.</li>
  <li><strong>Eş Durumu veya Sağlık Mazereti:</strong> Kurumun başka bir ilde teşkilatının bulunmaması ya da eş/sağlık mazeretiyle yer değişikliğinin mümkün olmaması sebebiyle yapılan fesihlerde 1 yıl yasağı uygulanmaz.</li>
  <li><strong>Kısmi Zamanlı veya Proje Süreli Sözleşmeler:</strong> Tam zamanlı olmayan kısmi süreli veya belirli süreli proje görevlerinin sona ermesi fesih yasağı doğurmaz.</li>
  <li><strong>4/A Kadrolu Memurluğa ve KİT’lere Geçiş:</strong> 4/B sözleşmeliyken <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Merkezi Atama</a> ile 657 4/A memur kadrosuna, 399 KHK KİT pozisyonuna veya akademik kadrolara geçişlerde <strong>1 yıl bekleme kuralı kesinlikle uygulanmaz</strong>.</li>
</ol>

<h2>3. Öğrenim Düzeyine Göre KPSS Puan Türleri ve Taban Barajlar</h2>
<p>Her 4/B ilanı, pozisyonun nitelik düzeyine göre yalnızca ilgili KPSS B puan türünü kabul eder. Lisans mezunu bir aday ön lisans (P93) veya lise (P94) kadrosuna başvuruda bulunamaz; ÖSYM üst öğrenim kısıtı bu noktada kesindir. Puan türünüzü ve tahmini net karşılığını <a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama Aracı</a> ile kontrol edebilirsiniz.</p>
<table>
  <thead>
    <tr>
      <th>Öğrenim Düzeyi</th>
      <th>Puan Türü</th>
      <th>Tipik İlan Barajı</th>
      <th>Yaygın 4/B Pozisyonları</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Lisans (4 Yıllık)</td>
      <td>KPSS P3</td>
      <td>60 – 70 Puan (Sıralama)</td>
      <td>Büro Personeli, Mühendis, Mimar, Psikolog, Sosyal Çalışmacı, Hemşire, Avukat</td>
    </tr>
    <tr>
      <td>Ön Lisans (2 Yıllık)</td>
      <td>KPSS P93</td>
      <td>60 – 70 Puan (Sıralama)</td>
      <td>Tekniker, Sağlık Teknikeri, Büro Personeli, Koruma ve Güvenlik Görevlisi</td>
    </tr>
    <tr>
      <td>Ortaöğretim (Lise)</td>
      <td>KPSS P94</td>
      <td>55 – 65 Puan (Sıralama)</td>
      <td>Destek Personeli (Temizlik, Şoför, Aşçı, Kaloriferci), Teknisyen, Güvenlik</td>
    </tr>
  </tbody>
</table>

<h2>4. Aday Senaryosu: Puan, Sertifika ve ÖSYM Kodu Uyumu</h2>
<p>Örneğin İşletme lisans mezunu (ÖSYM kodu <strong>4431</strong>) ve KPSS P3 puanı <strong>78,40</strong> olan bir aday, üniversite 4/B Büro Personeli ilanlarına sertifikasız başvurabilirken; VHKİ veya Bilgisayar İşletmeni kadroları için ayrıca <strong>6225</strong> (MEB onaylı Bilgisayar İşletmenliği Sertifikası veya transkriptte 2 dönem bilgisayar dersi muafiyeti) şartını sağlamak zorundadır. Sürücü kadrolarında ise <strong>6519</strong> (B sınıfı) ya da <strong>6551</strong> (C/CE sınıfı) ehliyetlerin son başvuru gününden önce Nüfus Müdürlüğü tarafından tescil edilmiş olması şarttır.</p>

<h2>5. 3+1 Sistemi ile 4/B’den 4/A Memur Kadrosuna Geçiş</h2>
<p>7433 sayılı Kanun ile kalıcı hale getirilen <strong>3+1 modeli</strong> sayesinde 4/B sözleşmeli olarak göreve başlayan personel aynı kurumda <strong>3 yıllık fiili hizmet süresini</strong> (askerlik, ücretsiz doğum izni hariç) doldurduğunda talebi halinde bulunduğu yerde 657 4/A memur kadrosuna atanır. Kadroya geçiş sonrası 1 yıl daha aynı görev yerinde çalışma yükümlülüğü bulunur; dördüncü yıl tamamlandığında tüm nakil ve görevde yükselme hakları tam olarak açılır. Geniş bilgi için <a href="/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/">Sözleşmeli Kadroya Geçiş ve Tayin Rehberi</a>’ni okuyabilirsiniz.</p>

<h2>6. Başvuru Öncesi 5 Maddelik Hata Önleme Kontrolü</h2>
<ol>
  <li>Mezuniyet belgenizin YÖKSİS üzerinde göründüğünü ve ilandaki 4 haneli ÖSYM nitelik koduyla birebir örtüştüğünü doğrulayın.</li>
  <li>Başvuru kanalı <a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı</a> ise aynı kurum ilanında yalnızca <strong>tek bir pozisyona</strong> başvuru yapabileceğinizi unutmayın.</li>
  <li>Sertifika, SRC, psikoteknik ve özel güvenlik kimlik kartlarının geçerlilik tarihinin dolmamış ve belge tarihinin ilan son gününden önce alınmış olmasına dikkat edin.</li>
  <li>SGK tescil dökümü ve adli sicil belgelerini mutlaka e-Devlet’ten <strong>barkodlu PDF</strong> olarak indirin; ekran görüntüsü yüklemeyin.</li>
  <li>Asil yerleşemeseniz bile yedek listeleri kurum web sitesinden haftalık takip edin; çok sayıda aday evrak teslim etmediği için yedeklerden sırayla çağrı yapılır.</li>
</ol>
""",
        "faqs": [
            ("4/B sözleşmeli personel olarak çalışırken başka kurumun 4/B ilanına başvurabilir miyim?", "Hayır. Unvan değişikliği (örneğin büro personeliyken mühendis veya tekniker olma) gibi mevzuat istisnaları dışında, mevcut 4/B sözleşmesini tek taraflı feshedenler 1 yıl geçmeden başka bir 4/B pozisyonuna atanamaz."),
            ("4/B kadrolarında mülakat yapılıyor mu?", "Bakanlıkların ve devlet üniversitelerinin büro, hemşire, tekniker, mühendis ve destek personeli 4/B alımlarının büyük çoğunluğu mülakatsız, doğrudan KPSS puan üstünlüğüyle yapılır. Adalet Bakanlığı ve KYK yurt yönetimi gibi bazı alımlarda sözlü/uygulama sınavı uygulanır."),
            ("Üniversite 4/B personelinin başka şehre tayin hakkı var mıdır?", "Üniversitelerin başka illerde teşkilatı bulunmadığı için 4/B döneminde kurum içi iller arası tayin mümkün değildir; 3+1 kapsamında 4/A kadrosuna geçtikten sonra muvafakat veya kurumlar arası nakil süreci izlenir."),
            ("4/B sözleşmeliden ÖSYM merkezi atamaya (4/A veya KİT 399) geçerken 1 yıl beklenir mi?", "Hayır. 1 yıl bekleme yasağı yalnızca 4/B’den başka bir 4/B pozisyonuna geçişlerde geçerlidir; 4/A memurluk ve 399 KİT atamalarında bekleme süresi uygulanmaz."),
        ],
    },
    {
        "slug": "kariyer-kapisi-basvuru-rehberi-adim-adim",
        "title": "Kariyer Kapısı (isealimkariyerkapisi.cbiko.gov.tr) Adım Adım Başvuru Rehberi",
        "category": "REHBER",
        "category_label": "Başvuru Rehberi",
        "date": "2026-12-09",
        "date_formatted": "09 Aralık 2026",
        "meta_description": "Cumhurbaşkanlığı Kariyer Kapısı üzerinden kamu personeli ilanlarına e-Devlet ile nasıl başvurulur? Belge yükleme, puan hatası çözümü ve başvuru takibi.",
        "excerpt": "Bakanlıklar ve kamu kurumlarının dijital başvuru merkezi Kariyer Kapısı’nda e-Devlet profili, PDF evrak yükleme, tercih onayı ve sık karşılaşılan sistem hatalarının çözümü.",
        "body_html": """
<p>Cumhurbaşkanlığı İnsan Kaynakları Ofisi tarafından geliştirilen <strong>Kariyer Kapısı Kamu İşe Alım Platformu</strong> (<code>isealimkariyerkapisi.cbiko.gov.tr</code>), Türkiye’deki bakanlıkların, genel müdürlüklerin, düzenleyici-denetleyici kurumların ve pek çok devlet üniversitesinin personel alım başvurularını tek bir dijital çatı altında toplar. Posta masrafını ve şahsen evrak teslimi yükünü ortadan kaldıran sistem, doğrudan <strong>e-Devlet Kapısı</strong> entegrasyonu ile çalışır.</p>

<h2>1. Adım: e-Devlet ile Giriş ve Otomatik Profil Senkronizasyonu</h2>
<p>Kariyer Kapısı’na giriş yapmak için ayrı bir kullanıcı adı veya şifre oluşturmanız gerekmez. Ana ekrandaki <strong>“e-Devlet ile Giriş”</strong> butonuna tıklayarak T.C. Kimlik Numaranız ve e-Devlet şifrenizle oturum açabilirsiniz. İlk girişinizde kimlik bilgileriniz, yerleşim yeri adresiniz, YÖKSİS mezuniyet kayıtlarınız, ÖSYM KPSS/YDS puanlarınız ve askerlik durumunuz ilgili kamu veri tabanlarından otomatik olarak çekilir.</p>
<p><strong>Kritik Kontrol:</strong> Mezuniyet bilginiz YÖKSİS’te görünmüyorsa (örneğin 2008 öncesi mezuniyetler veya yurt dışı diploma denkliği), profil menüsündeki <em>“Diğer Belgelerim”</em> sekmesinden YÖK Denklik Belgesi veya onaylı diploma PDF’ini manuel yüklemelisiniz. Aksi halde sistem ilan şartlarını sağlamadığınız uyarısı verir.</p>

<h2>2. Adım: İlan Seçimi, Alt Pozisyonlar ve Tek Tercih Kuralı</h2>
<p>Sol menüde yer alan <strong>“İlanlar”</strong> sekmesinden başvurusu aktif olan tüm kamu kurumlarını filtreleyebilirsiniz. Bir ilana tıkladığınızda sistem, ilandaki alt pozisyonların listesini (örneğin İstanbul Büro Personeli, Ankara Mühendis, İzmir Destek Personeli) ve her pozisyon için aranan KPSS puan türünü gösterir.</p>
<ul>
  <li><strong>Tek Pozisyon Kuralı:</strong> Aynı kurumun tek ilanındaki pozisyonlardan kural olarak <strong>yalnızca bir tanesine</strong> başvuru yapılabilir. İkinci bir pozisyona başvurmak isterseniz önce mevcut başvurunuzu iptal etmeniz gerekir.</li>
  <li><strong>Anlık Puan ve Bölüm Filtresi:</strong> KPSS puanınız ilandaki taban barajın (örneğin 60 veya 70 puan) altındaysa veya puan türü tutmuyorsa sistem “Başvur” butonunu kilitler.</li>
</ul>

<h2>3. Adım: Ek Belgelerin PDF Formatında Hazırlanması ve Yüklenmesi</h2>
<p>Başvuru sihirbazının <em>“Belge Yükleme”</em> ekranında, kılavuzda istenen evrakların eksiksiz ve okunaklı biçimde sisteme eklenmesi gerekir. En sık istenen belgeler ve format kuralları aşağıdaki tabloda özetlenmiştir:</p>
<table>
  <thead>
    <tr>
      <th>İstenen Belge</th>
      <th>Alınacak Kaynak</th>
      <th>Format &amp; Dikkat Edilecek Husus</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>SGK Tescil ve Hizmet Dökümü</td>
      <td>e-Devlet (SGK)</td>
      <td>Barkodlu PDF olmalı; tecrübe şartı varsa İşyeri Unvan Listesi seçilmeli</td>
    </tr>
    <tr>
      <td>Sertifika / Ehliyet / ÖGG Kartı</td>
      <td>e-Yaygın / İlgili Kurum</td>
      <td>ÖGG ve ehliyetler önlü-arkalı tek PDF olarak birleştirilmeli</td>
    </tr>
    <tr>
      <td>YDS / YÖKDİL Sonuç Belgesi</td>
      <td>ÖSYM AİS</td>
      <td>Otomatik çekilmezse doğrulama kodlu sonuç PDF’i yüklenmeli</td>
    </tr>
    <tr>
      <td>Özgeçmiş / Niyet Mektubu</td>
      <td>Aday Tarafından</td>
      <td>Genellikle 2–5 MB sınırını aşmayan sade PDF dosya</td>
    </tr>
  </tbody>
</table>
<p>Belgelerin hazırlanması için <a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet Başvuru Belgeleri Kontrol Listesi</a> rehberimizden tek tek kaynak adlarını kontrol edebilirsiniz.</p>

<h2>3.5. Aday Senaryosu: 4/B Büro Personeli Başvurusunda Evrak Akışı</h2>
<p>Örneğin bir bakanlığın taşra teşkilatına 4/B Büro Personeli olarak başvuracak İşletme mezunu bir adayın Kariyer Kapısı üzerindeki adım adım akışı şu şekildedir:</p>
<ol>
  <li>Aday e-Devlet şifresiyle giriş yaptıktan sonra <em>“Eğitim Bilgilerim”</em> sekmesinden YÖKSİS lisans kaydının otomatik geldiğini doğrular ve KPSS P3 puanını <em>“KPSS Bilgilerim”</em> altından kontrol eder.</li>
  <li>İlanda yalnızca KPSS P3 puanı ve lisans mezuniyeti aranıyorsa ekstra sertifika yüklemesi gerekmez; ancak ilanda <strong>6225 bilgisayar işletmenliği</strong> şartı varsa aday ya MEB onaylı sertifikasını ya da üniversitede iki dönem bilgisayar dersi aldığını gösteren onaylı transkriptini <em>“Sertifika / Transkript”</em> alanına PDF olarak yükler.</li>
  <li>Başvuru sihirbazının son adımında tercih ettiği ili seçer, kvkk ve beyan kutucuklarını işaretleyip işlemi onaylar.</li>
</ol>

<h2>4. Adım: “Başvuruyu Tamamla” Onayı ve Başvuru Takibi</h2>
<p>Belge yükleme adımından sonra ekranda görünen özet bilgi formunu okuyup <strong>“Başvuruyu Tamamla / Onayla”</strong> butonuna basmanız zorunludur. Yalnızca taslak aşamasında bırakılan işlemler geçersiz sayılır ve son başvuru saati geçtiğinde değerlendirmeye alınmaz. Onay sonrası <strong>“Başvurularım”</strong> sekmesinde ilanın karşısında <em>“Başvuru Alındı”</em> ibaresini gördüğünüzden emin olun ve <strong>Başvuru Alındı Belgesi</strong>ni cihazınıza kaydedin.</p>
<p>Başvuru kapandıktan sonra kurumun komisyonu yüklenen belgeleri tek tek inceler. Ön değerlendirme sonuçları genellikle son başvuru tarihinden sonraki <strong>10 ila 25 gün içinde</strong> hem ilgili bakanlığın resmi duyuru sayfasında hem de Kariyer Kapısı’ndaki <em>“Sınav / Yerleştirme Sonuçlarım”</em> sekmesinde ilan edilir. Mülakatlı alımlarda sınav giriş belgesi de yine bu panel üzerinden indirilir.</p>

<h2>5. Sık Karşılaşılan Hatalar ve Pratik Çözümleri</h2>
<ul>
  <li><strong>“KPSS puanı bulunamadı” hatası:</strong> ÖSYM web servislerindeki geçici yoğunluktan kaynaklanabilir. Profil ekranında 15 dakika arayla <em>“Bilgileri Güncelle”</em> butonuna basın ve tarayıcı önbelleğini temizleyerek tekrar oturum açın.</li>
  <li><strong>“Bölümünüz bu ilanla uyumlu değil” uyarısı:</strong> Diplomanızdaki bölüm adı ile kılavuzdaki ÖSYM nitelik kodu birebir eşleşmiyor olabilir. Çift anadal, yan dal veya YÖK eşdeğerlik kararınız varsa YÖK eşdeğerlik yazısını sisteme yükleyip kurum insan kaynaklarıyla iletişime geçin.</li>
  <li><strong>Yabancı dil puanı eşdeğerlik sorunu:</strong> YDS yerine TOEFL iBT veya PTE Academic belgesi kullanan adayların, ÖSYM’nin güncel eşdeğerlik tablosuna göre denkliğini gösterir belgeyi <em>“Diğer Belgelerim”</em> kısmından eklemesi gerekir.</li>
  <li><strong>Son gün saat 23.59 kilidi:</strong> Başvuruların büyük bölümü son gün 18.00–23.59 saatlerinde yoğunlaştığından sistem yavaşlayabilir; başvuruyu son günden en az 24 saat önce tamamlamak güvenlidir.</li>
  <li><strong>Başvuru düzeltme ve iptal:</strong> Son başvuru süresi dolmadan <em>“Başvurularım”</em> ekranından başvuruyu iptal edip yeniden düzenleyebilirsiniz; süre dolduktan sonra kesinlikle değişiklik yapılamaz.</li>
</ul>

<h2>6. Güvenlik ve Son Başvuru Takvimi Tavsiyesi</h2>
<p>Kariyer Kapısı üzerinden yapılan başvurularda hiçbir adaydan banka havalesi, başvuru harcı veya dosya ücreti talep edilmez. Tüm bildirimler yalnızca e-Devlet, Kariyer Kapısı ve ilgili kurumun resmi <code>.gov.tr</code> adresi üzerinden takip edilmelidir; SMS veya sosyal medyadan gelen sahte ödeme linklerine kesinlikle itibar etmeyiniz.</p>
""",
        "faqs": [
            ("Kariyer Kapısı’nda başvurumu yaptıktan sonra belge değiştirebilir miyim?", "Evet. İlanın son başvuru tarihi ve saati dolmadan 'Başvurularım' menüsünden mevcut başvurunuzu iptal edip yeni belgelerle tekrar başvuru yapabilirsiniz."),
            ("Aynı kurumun birden fazla şehrine veya pozisyonuna başvurabilir miyim?", "Kural olarak Kariyer Kapısı ilanlarında tek ilan numarası altında yalnızca 1 pozisyon ve 1 şehir seçilebilir. Farklı kurumların ilanlarına ise aynı anda başvurabilirsiniz."),
            ("Kariyer Kapısı mülakat sonuçları nereden açıklanır?", "Ön değerlendirme, yazılı/sözlü sınav daveti ve nihai yerleştirme sonuçları hem kurumun kendi resmi web sitesinde hem de Kariyer Kapısı 'Başvurularım' panelinde duyurulur."),
            ("Taslak başvuru geçerli sayılır mı?", "Hayır. 'Başvuruyu Tamamla' butonuna basılıp 'Başvuru Alındı' statüsü görülmedikçe başvuru komisyona iletilmez."),
        ],
    },
    {
        "slug": "kpss-puan-turleri-p3-p93-p94-hangi-kadrolar",
        "title": "KPSS Puan Türleri (P3, P93, P94, P10, P121) ve Hangi Kadrolara Başvurulur?",
        "category": "SINAV_KPSS",
        "category_label": "KPSS Rehberi",
        "date": "2026-12-08",
        "date_formatted": "08 Aralık 2026",
        "meta_description": "KPSS P3, P93, P94, KPSS A Grubu, DHBT ve Öğretmenlik puan türleri nedir? Hangi puan türüyle hangi kamu kadrolarına başvuru yapılabilir?",
        "excerpt": "KPSS Lisans (P3), Ön Lisans (P93), Ortaöğretim (P94), A Grubu (P48 vb.) ve DHBT puan türlerinin hesaplama ağırlıkları ve tercih edilebilecek devlet kadroları.",
        "body_html": """
<p>ÖSYM tarafından düzenlenen Kamu Personel Seçme Sınavı (KPSS), adayların öğrenim düzeyine ve girdiği oturumlara göre onlarca farklı puan türü üretir. Adayların hem sınav hazırlık sürecini doğru planlaması hem de yanlış puan türüyle geçersiz başvuru yapmaması için P3, P93, P94 ve A Grubu puan türlerinin kapsamını net biçimde bilmesi gerekir.</p>

<h2>1. KPSS B Grubu Puan Türleri (Merkezi Atama &amp; 4/B Sözleşmeli)</h2>
<p>B Grubu kadrolar; bakanlıklar, belediyeler, üniversiteler, KİT’ler ve taşra teşkilatlarındaki memur, VHKİ, mühendis, tekniker, hemşire, şoför ve destek personeli gibi kadroları kapsar. B Grubu puanlarının hesaplanmasında yalnızca <strong>Genel Yetenek (%50)</strong> ve <strong>Genel Kültür (%50)</strong> testleri esas alınır ve sonuçlar açıklandığı tarihten itibaren <strong>2 yıl geçerlidir</strong>.</p>
<table>
  <thead>
    <tr>
      <th>Puan Türü</th>
      <th>Öğrenim Düzeyi</th>
      <th>Sınav Dönemi</th>
      <th>Başlıca Tercih Edilebilen Kadrolar</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>KPSS P3</strong></td>
      <td>4 Yıllık Lisans</td>
      <td>Çift Yıllar (B Grubu) &amp; Tek Yıllar (A/Öğrt. ile birlikte)</td>
      <td>VHKİ, Bilgisayar İşletmeni, Mühendis, Avukat, Sosyolog, Psikolog, Zabıt Katibi, POMEM</td>
    </tr>
    <tr>
      <td><strong>KPSS P93</strong></td>
      <td>2 Yıllık Ön Lisans</td>
      <td>Yalnızca Çift Yıllar (2024, 2026, 2028)</td>
      <td>Tekniker, Sağlık Teknikeri, Büro Personeli, İKM, Koruma ve Güvenlik Görevlisi</td>
    </tr>
    <tr>
      <td><strong>KPSS P94</strong></td>
      <td>Ortaöğretim (Lise)</td>
      <td>Yalnızca Çift Yıllar (2024, 2026, 2028)</td>
      <td>Destek Personeli (Şoför, Temizlik, Aşçı, Kaloriferci), Teknisyen, Zabıta, İtfaiye Eri</td>
    </tr>
  </tbody>
</table>

<h2>2. Üst Öğrenim Kuralı: Öğrenci ve Mezunların Dikkat Etmesi Gereken Nokta</h2>
<p>ÖSYM kuralları gereği KPSS’ye başvuru aşamasında birden fazla öğrenim düzeyini birleştiremezsiniz; aday en son mezun olduğu öğrenim düzeyinden sınava girer. Lisans programında öğrenci olan bir aday henüz lisans diplomasını almadığı için (daha önce bitirilmiş bir ön lisans programı yoksa) <strong>KPSS P94</strong>, önceden bitirilmiş ön lisans diploması varsa <strong>KPSS P93</strong> sınavına katılabilir. Ancak lisans diploması tescil edildiği anda P93/P94 tercihleri merkezi yerleştirmede kullanılamaz.</p>

<h2>3. KPSS A Grubu (Kariyer Meslekleri) Puan Türleri (P1–P48)</h2>
<p>Kaymakamlık, müfettiş yardımcılığı, bakanlık uzman yardımcılığı ve BDDK/SPK/Rekabet Kurumu gibi üst kurul kadrolarına girmek için Genel Yetenek–Genel Kültür oturumuna ek olarak <strong>Alan Bilgisi</strong> (Hukuk, İktisat, Maliye, İşletme, Muhasebe, Kamu Yönetimi, Uluslararası İlişkiler, Çalışma Ekonomisi, İstatistik) testlerine girilir. Bu testlerden 48 ayrı puan türü hesaplanır ve A Grubu puanları da <strong>2 yıl geçerlidir</strong>.</p>
<ul>
  <li><strong>KPSS P48:</strong> Gelir Uzman Yardımcılığı (GUY), Vergi Müfettiş Yardımcılığı ve Hazine Kontrolörlüğü alımlarında temel puan türüdür (GY-GK %20 + Hukuk, İktisat, Maliye, Muhasebe %20’şer ağırlıklıdır).</li>
  <li><strong>KPSS P14 / P29 / P35:</strong> İktisat, Kamu Yönetimi ve Uluslararası İlişkiler ağırlıklı dış ticaret ve bakanlık uzman yardımcılıklarında istenir.</li>
  <li><strong>KPSS P4 / P6:</strong> Hukuk veya Maliye ağırlıklı teftiş kurulu sınavlarında kullanılır.</li>
</ul>

<h2>4. Öğretmenlik (P10, P121) ve Din Hizmetleri (DHBT P122–P124)</h2>
<p>MEB öğretmenlik atamalarında Genel Yetenek–Genel Kültür + Eğitim Bilimleri ile oluşan <strong>P10</strong> ve Alan Bilgisi (ÖABT) dahil edilen <strong>P121</strong> puanları kullanılır; öğretmenlik puanlarının geçerlilik süresi <strong>1 yıldır</strong>. Bu nedenle öğretmen adayları her yıl sınava girmek durumundadır. Diyanet İşleri Başkanlığı’nın İmam-Hatip, Müezzin-Kayyım ve Kur’an Kursu Öğreticisi alımlarında ise DHBT oturumu sonucu hesaplanan <strong>P122 (Ortaöğretim), P123 (Ön Lisans) ve P124 (Lisans)</strong> puan türleri esas alınır ve 2 yıl geçerlidir.</p>

<h2>5. Puan Türlerine Göre Rekabet ve Gerçekçi Taban Puan Bantları</h2>
<p>Aynı sayısal puan, sınavın yapıldığı yılın Türkiye ortalamasına ve standart sapmasına bağlı olarak farklı sıralamalar getirebilir. Ancak son atama dönemlerindeki genel eğilim şu şekildedir:</p>
<ul>
  <li><strong>60 – 70 Bandı:</strong> Belediye zabıta ve itfaiye alımları (uygulamalı parkur + mülakatlı), bazı sözleşmeli sağlık destek pozisyonları ve taşra yardımcı hizmetler.</li>
  <li><strong>70 – 78 Bandı:</strong> Adalet Bakanlığı zabıt katipliği ve İKM alımları, KYK yurt yönetim personeli, üniversite 4/B hemşirelik ve taşra destek personeli ilanları.</li>
  <li><strong>78 – 84 Bandı:</strong> Üniversite 4/B büro personeli, bakanlık taşra sözleşmeli teknik/idari alımları ve mühendislik branşlarının bir kısmı.</li>
  <li><strong>85+ Bandı:</strong> ÖSYM Merkezi Atama (657 4/A memur ve 399 KİT kadroları), 4001/3001 genel kodlu VHKİ ve büyükşehir merkez teşkilatı kadroları.</li>
</ul>

<h2>6. Sınava Girmeden Önce Puan Hedefi Belirleme Örneği</h2>
<p>Örneğin ön lisans düzeyinden (KPSS P93) 120 soruda yaklaşık <strong>72–75 net</strong> çıkaran bir aday genellikle 81–84 puan bandına ulaşır ve bu puanla hem kendi bölümünün 3xxx nitelik kodlu merkezi atamalarında hem de üniversite 4/B büro/tekniker alımlarında güçlü rekabet şansı yakalar. Aynı adayın 65–70 puan bandında kalması halinde ise ehliyet (6519/6551), özel güvenlik kartı (6217/6218) veya F klavye (6506) gibi tamamlayıcı belgelerle rekabetin daha düşük olduğu niş ilanlara yönelmesi kritik önem taşır.</p>

<h2>7. Puan Hesaplama ve Strateji Önerisi</h2>
<p>Güncel netlerinizle P3, P93 veya P94 puanınızı hemen hesaplamak için <a href="/araclar/kpss-puan-hesaplama/">2026 KPSS Puan Hesaplama Aracı</a>’nı kullanabilir, merkezi yerleştirme tercih taktiği için <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Merkezi Atama Tercih Stratejisi</a> rehberimize göz atabilirsiniz.</p>
""",
        "faqs": [
            ("Tek yıllarda (örneğin 2025 veya 2027) KPSS P93 ve P94 sınavı yapılır mı?", "Hayır. KPSS Ön Lisans (P93) ve Ortaöğretim (P94) sınavları yalnızca çift yıllarda (2024, 2026, 2028) yapılır. Tek yıllarda yalnızca Lisans (GY-GK, Eğitim Bilimleri ve A Grubu) oturumları düzenlenir."),
            ("2024 KPSS puanı 2026 yılında geçerli midir?", "2024 KPSS sonuçlarının açıklandığı tarihten itibaren 2 yıllık geçerlilik süresi, 2026 KPSS sonuçlarının açıklanmasıyla (veya 2 yıl dolduğunda) sona erer."),
            ("Lisans mezunu biri P94 veya P93 ile ilanlara başvurabilir mi?", "Hayır. Lisans mezuniyetinden sonra alt öğrenim düzeyindeki (ortaöğretim ve ön lisans) KPSS puanlarıyla kamu personeli alımlarına başvurulamaz."),
            ("KPSS P3 ile P48 arasındaki fark nedir?", "P3 yalnızca Genel Yetenek ve Genel Kültür testlerinden hesaplanır (B Grubu memurluk/4B için); P48 ise GY-GK yanında Hukuk, İktisat, Maliye ve Muhasebe alan testlerini de içerir (A Grubu uzmanlık/müfettişlik için)."),
        ],
    },
    {
        "slug": "guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi",
        "title": "Güvenlik Soruşturması ve Arşiv Araştırması Rehberi (7315 Sayılı Kanun)",
        "category": "MEVZUAT_MAAS",
        "category_label": "Kamu Mevzuatı",
        "date": "2026-12-07",
        "date_formatted": "07 Aralık 2026",
        "meta_description": "7315 sayılı Kanun kapsamında güvenlik soruşturması ve arşiv araştırması nedir, kimlere yapılır, kaç gün sürer ve olumsuz karara nasıl itiraz edilir?",
        "excerpt": "Kamu kurumlarına atanmaya hak kazanan adayların tabi tutulduğu arşiv araştırması ve güvenlik soruşturmasının yasal dayanağı, süresi, komisyon kriterleri ve dava hakları.",
        "body_html": """
<p>Kamu kurum ve kuruluşlarına ilk defa veya yeniden atanmaya hak kazanan adayların göreve başlamadan önce geçmek zorunda olduğu en kritik aşama, <strong>7315 sayılı Güvenlik Soruşturması ve Arşiv Araştırması Kanunu</strong> kapsamında yürütülen inceleme sürecidir. 17 Nisan 2021 tarihinde yürürlüğe giren bu Kanun ve 3 Haziran 2022 tarihli Yönetmelik, inceleme kapsamını ve hakları açık sınırlarla belirlemiştir.</p>

<h2>1. Arşiv Araştırması ile Güvenlik Soruşturması Arasındaki Fark</h2>
<p>7315 sayılı Kanun iki işlemi net biçimde ayırarak her kamu personeline güvenlik soruşturması yapılmasının önüne geçmiştir:</p>
<table>
  <thead>
    <tr>
      <th>Kriter</th>
      <th>Arşiv Araştırması (Md. 4)</th>
      <th>Güvenlik Soruşturması (Md. 5)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Kimlere Yapılır?</strong></td>
      <td>Statüsü ne olursa olsun (4/A, 4/B, 4/D, 399) kamu görevine ilk kez veya yeniden atanacak <em>herkese</em>.</td>
      <td>Gizlilik dereceli birimler, TSK, Emniyet, Jandarma, MİT, Sahil Güvenlik, ceza infaz kurumları, öğretmenler ve üst kademe yöneticilere.</td>
    </tr>
    <tr>
      <td><strong>Neye Bakılır?</strong></td>
      <td>Kişinin adli sicil kaydı, kollukça halen aranıp aranmadığı, tahdit bulunup bulunmadığı ve kesinleşmiş mahkeme kararları.</td>
      <td>Arşiv araştırmasına ek olarak; görevin gerektirdiği güvenilirlik, yabancı devletlerle ilişki ve kurum güvenliğini etkileyen somut haller.</td>
    </tr>
    <tr>
      <td><strong>Yasal Süre</strong></td>
      <td>En geç <strong>30 iş günü</strong> içinde tamamlanır.</td>
      <td>En geç <strong>60 iş günü</strong> içinde tamamlanır.</td>
    </tr>
  </tbody>
</table>

<h2>2. Değerlendirme Komisyonu Nasıl Çalışır?</h2>
<p>Emniyet Genel Müdürlüğü, Jandarma Genel Komutanlığı, MİT Başkanlığı veya mahalli mülki idare amirlikleri tarafından toplanan bilgiler yorum yapılmaksızın atamayı yapacak kurumda kurulan en az 5 kişilik <strong>Değerlendirme Komisyonu</strong>’na gönderilir. Komisyon tek başına herhangi bir istihbari notla karar veremez; elde edilen bilginin güncelliğini, kesinleşmiş yargı kararına dayanıp dayanmadığını ve adayın atanacağı kadronun niteliğiyle bağını nesnel ölçütlerle değerlendirir.</p>

<h2>3. Adayların En Çok Sorduğu 5 Hukuki Durum</h2>
<ul>
  <li><strong>HAGB (Hükmün Açıklanmasının Geri Bırakılması):</strong> HAGB kararı kural olarak adli sicil (sabıka) kaydında görünmez ve tek başına memuriyete mutlak engel değildir. Ancak 657 DMK md. 48/A-5 kapsamındaki yüz kızartıcı suçlar veya gizlilik dereceli birimlerde Değerlendirme Komisyonu dosya içeriğini inceleyebilir.</li>
  <li><strong>İdari Para Cezaları ve Trafik Cezaları:</strong> Trafik cezaları, vergi borçları veya icra takipleri arşiv araştırmasına engel teşkil etmez.</li>
  <li><strong>Hakkında Beraat veya Takipsizlik (KYOK) Verilen Dosyalar:</strong> Beraat veya kovuşturmaya yer olmadığı kararıyla sonuçlanan dosyalar tek başına atama iptal gerekçesi yapılamaz; Danıştay içtihatları bu konuda aday lehinedir.</li>
  <li><strong>Yakın Akraba Durumu:</strong> Cezaların şahsiliği ilkesi gereği, adayın kendisiyle doğrudan somut irtibatı bulunmayan üçüncü kişi veya uzak akrabaların işlemleri tek başına olumsuz karar sebebi sayılamaz.</li>
  <li><strong>Evrak Teslimi Sonrası Bekleme:</strong> Atama evraklarını (<a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet belgeleri</a>) teslim ettikten sonra toplu alımlarda yazışmalar nedeniyle tebligatın gelmesi ortalama <strong>45–90 gün</strong> sürebilir.</li>
</ul>

<h2>4. Atama Sürecinde Adım Adım Güvenlik Soruşturması İşleyişi</h2>
<p>Adayların en çok merak ettiği hususlardan biri incelemenin nasıl başlatıldığıdır. Atama sonuçları açıklandıktan sonra aday evraklarını kuruma teslim ettiğinde süreç şu sırayla işler:</p>
<ol>
  <li><strong>Form Teslimi:</strong> Aday kurumun talep ettiği <em>Güvenlik Soruşturması ve Arşiv Araştırması Formu</em>nu eksiksiz doldurur (geçmiş adres bilgileri ve kimlik bilgileri MERNİS ile uyumlu olmalıdır).</li>
  <li><strong>Resmi Yazışma:</strong> Kurum insan kaynakları birimi, adayın ikamet ettiği il valiliğine veya doğrudan Emniyet Genel Müdürlüğü / Jandarma / MİT birimlerine resmi yazı gönderir.</li>
  <li><strong>Araştırma ve Raporlama:</strong> İlgili güvenlik birimleri yasal 30/60 iş günü içinde yalnızca somut adli ve idari kayıtları kuruma bildirir.</li>
  <li><strong>Komisyon Kararı ve Tebligat:</strong> Kurum Değerlendirme Komisyonu olumsuz bir kayıt yoksa onay verir ve adaya atama tebligatı (genellikle ikamet adresine iadeli taahhütlü posta veya e-Devlet/SMS yoluyla) gönderilir. Tebligattan itibaren aynı ildeyse <strong>1 iş günü</strong>, başka ildeyse <strong>15 gün</strong> içinde göreve başlama süresi tanınır.</li>
</ol>

<h2>5. Olumsuz Sonuç Halinde Dava, Bilgi Edinme ve İtiraz Hakkı</h2>
<p>Güvenlik soruşturması veya arşiv araştırmasının olumsuz sonuçlanması nedeniyle ataması yapılmayan veya iptal edilen aday, kararın kendisine tebliğ edildiği tarihten itibaren <strong>60 gün içinde</strong> yetkili İdare Mahkemesi’nde <em>yürütmenin durdurulması istemli iptal davası</em> açabilir. Anayasa Mahkemesi’nin önceki iptal kararları sonrasında yürürlüğe giren 7315 sayılı Kanun, idarenin keyfi takdir yetkisini sınırlandırmış ve somut gerekçe zorunluluğu getirmiştir; bu nedenle soyut veya zamanaşımına uğramış/beraatle sonuçlanmış kayıtlara dayalı işlemlerde idari yargıdan iptal kararı çıkma oranı oldukça yüksektir.</p>

<h2>6. Sık Yapılan Hatalar ve Örnek Vaka</h2>
<p>Adayların form doldururken eski ikamet adreslerini eksik bırakması, telefon/iletişim numarasını güncel tutmaması veya polis merkezinden çağrılan bilgi teyidine geç yanıt vermesi sürecin gereksiz yere uzamasına yol açmaktadır. Örneğin taşra üniversitesine 4/B memur olarak atanan bir adayın 5 yıl önce mezun olduğu şehirdeki yurt adresi sistemle uyuşmadığında mahalli araştırma yazışması ek 20 gün uzayabilmektedir; formu e-Devlet tarihçeli yerleşim yeri belgesine bakarak doldurmanız en hızlı sonucu sağlar. Ayrıca 657 sayılı Kanun’un genel şartları hakkında <a href="/rehber/657-devlet-memurlari-kanunu-genel-basvuru-sartlari/">657 DMK Madde 48 Rehberi</a>’ni inceleyebilirsiniz.</p>
""",
        "faqs": [
            ("Güvenlik soruşturması sürerken başka bir kurumun ilanına başvurabilir miyim?", "Evet. Atama tebligatı gelip göreve başlama imzası atılana kadar diğer açık kamu ilanlarına başvurmanızda yasal engel yoktur."),
            ("HAGB kararı güvenlik soruşturmasını kesin olumsuz etkiler mi?", "Hayır. HAGB bir mahkumiyet hükmü değildir; Değerlendirme Komisyonu suçun niteliğini ve kadroyla ilgisini inceler, olumsuz karar halinde idari yargı yolu açıktır."),
            ("Adli sicil kaydını e-Devlet’ten alırken hangi seçenek seçilmelidir?", "Başvuru ve atama aşamasında kurum türü 'Resmi', belgenin verileceği neden ise 'Devlet Memuriyeti' olarak seçilmelidir."),
            ("Arşiv araştırması neden 30 iş gününden uzun sürebiliyor?", "30 iş günü emniyet ve mülki amirliklerin cevap süresidir; buna evrakın kurum içi değerlendirme komisyonunda incelenmesi ve atama onay süreci eklendiğinde toplam süre 1,5–3 ayı bulabilir."),
        ],
    },
    {
        "slug": "657-devlet-memurlari-kanunu-genel-basvuru-sartlari",
        "title": "657 Sayılı Devlet Memurları Kanunu Genel Başvuru Şartları (Madde 48)",
        "category": "MEVZUAT_MAAS",
        "category_label": "Kamu Mevzuatı",
        "date": "2026-12-06",
        "date_formatted": "06 Aralık 2026",
        "meta_description": "657 sayılı Devlet Memurları Kanunu 48. madde kapsamında devlet memuru olmanın genel ve özel şartları, yüz kızartıcı suçlar, istifa bekleme süreleri ve aday memurluk.",
        "excerpt": "Devlet memurluğuna girişte aranan 657 DMK 48. madde genel şartları, yüz kızartıcı suç kapsamı, memuriyetten istifa dönüş süreleri ve asalet tasdiki.",
        "body_html": """
<p>Türkiye’de kamu personel rejiminin temel yasası olan <strong>657 sayılı Devlet Memurları Kanunu</strong>, memuriyete giriş koşullarını, hakları, ödevleri ve disiplin esaslarını düzenler. Hemen her kamu alım duyurusunun ilk maddesinde yer alan <em>“657 sayılı Kanunun 48. maddesindeki genel şartları taşımak”</em> ibaresi, unvan ve kurum fark etmeksizin tüm adaylar için zorunlu olan ortak hukuki eşiği ifade eder.</p>

<h2>1. Madde 48/A — Devlet Memurluğuna Alınmada Genel Şartlar</h2>
<ol>
  <li><strong>Türk Vatandaşı Olmak:</strong> Türkiye Cumhuriyeti vatandaşlığı esastır. (Mavi Kart sahipleri 5901 sayılı Kanun gereği memuriyet kadrolarına atanamaz; yalnızca bazı akademik/özel statülü sözleşmelere tabi olabilir.)</li>
  <li><strong>Yaş Şartı (Md. 40):</strong> Genel olarak <strong>18 yaşını tamamlamış</strong> olmak gerekir. Bir meslek veya sanat okulunu bitirenler en az 15 yaşını doldurmak ve kazai rüşt kararı almak şartıyla atanabilir.</li>
  <li><strong>Öğrenim Şartı (Md. 41):</strong> Genel kanuni alt sınır ortaokul olmakla birlikte güncel memur ve sözleşmeli personel alımlarında en az lise, ön lisans veya lisans mezuniyeti aranmaktadır.</li>
  <li><strong>Kamu Haklarından Mahrum Bulunmamak:</strong> Mahkeme kararıyla kamu hizmetlerinden yasaklanmamış olmak.</li>
  <li><strong>Adli Sicil Şartı (Md. 48/A-5):</strong> Türk Ceza Kanununun 53. maddesinde belirtilen süreler geçmiş olsa bile; kasten işlenen bir suçtan dolayı <strong>1 yıl veya daha fazla süreyle hapis cezasına</strong> ya da affa uğramış olsa bile devletin güvenliğine karşı suçlar, Anayasal düzene karşı suçlar, zimmet, irtikâp, rüşvet, hırsızlık, dolandırıcılık, sahtecilik, güveni kötüye kullanma, hileli iflas, ihaleye fesat karıştırma, edimin ifasına fesat karıştırma, suçtan kaynaklanan malvarlığı değerlerini aklama veya kaçakçılık suçlarından mahkûm olmamak.</li>
  <li><strong>Askerlik Şartı (Md. 48/A-6):</strong> Askerlik durumu itibarıyla; askerlikle ilgisi bulunmamak, askerlik çağına gelmemiş bulunmak veya askerlik çağına gelmiş ise muvazzaf askerlik hizmetini yapmış yahut ertelenmiş veya yedek sınıfa geçirilmiş olmak.</li>
  <li><strong>Sağlık Şartı (Md. 48/A-7):</strong> 53. madde (engelli memur istihdamı) hükümleri saklı kalmak kaydıyla, görevini devamlı yapmasına engel olabilecek akıl hastalığı bulunmamak.</li>
</ol>

<h2>2. Madde 48/B — Özel Şartlar ve Kurum Kılavuzu</h2>
<p>Genel şartların yanında kurumlar, kadronun niteliğine göre Kanun’un 48/B maddesi uyarınca özel şartlar belirler. Bunlar genellikle mezun olunan bölüm (<a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM nitelik kodu</a>), asgari KPSS/YDS puanı, sürücü belgesi, 6225 bilgisayar işletmenliği sertifikası veya 30/35 yaş sınırıdır. Tüm özel şartların son başvuru tarihi itibarıyla sağlanmış olması zorunludur.</p>

<h2>3. İstihdam Statüleri Karşılaştırması (4/A, 4/B, 4/D, 399 KİT)</h2>
<table>
  <thead>
    <tr>
      <th>Statü</th>
      <th>Dayanak</th>
      <th>İş Güvencesi &amp; Tayin</th>
      <th>İstifa Sonrası Dönüş Kısıtı</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>4/A Kadrolu Memur</strong></td>
      <td>657 DMK m. 4/A</td>
      <td>Asli kadro, tam tayin hakkı</td>
      <td>Usulüne uygun istifada 6 ay, usulsüzde 1 yıl (Md. 97)</td>
    </tr>
    <tr>
      <td><strong>4/B Sözleşmeli</strong></td>
      <td>657 DMK m. 4/B</td>
      <td>3+1 yıl sonrası 4/A kadroya geçiş</td>
      <td>Fesih sonrası yeni 4/B için 1 yıl bekleme (4/A’ya geçişte yok)</td>
    </tr>
    <tr>
      <td><strong>399 KİT Sözleşmeli</strong></td>
      <td>399 sayılı KHK</td>
      <td>Kadro karşılığı sözleşmeli, yüksek maaş</td>
      <td>4/B yasağına tabi değil; KPSS ile serbest geçiş</td>
    </tr>
    <tr>
      <td><strong>4/D Sürekli İşçi</strong></td>
      <td>4857 İş Kanunu</td>
      <td>Sürekli işçi + TİS + 52 gün tediye</td>
      <td>657 bekleme sürelerine tabi değildir</td>
    </tr>
  </tbody>
</table>

<h2>4. Aday Memurluk, Asalet Tasdiki ve İstifa Bekleme Kuralları</h2>
<p>657 4/A kadrosuna ilk kez atanan memurlar en az <strong>1 yıl</strong>, en fazla <strong>2 yıl</strong> süren aday memurluk dönemine tabi tutulur. Bu sürede Temel Eğitim, Hazırlayıcı Eğitim ve Staj aşamalarını başarıyla tamamlayan adayların asaleti onaylanır. Aday memurluk döneminde diğer kurumlara nakil (md. 54) yapılamaz; ancak yeniden KPSS ile farklı bir unvana veya statüye yerleşme halinde usulüne uygun çekilme ve kurum muvafakati kuralları işler.</p>
<p><strong>İstifa Sonrası Bekleme Süreleri (657 m. 97):</strong> Memuriyetten kendi isteğiyle usulüne uygun çekilenler (yerine atanan gelene veya 1 ay dolana kadar görevine devam edenler) <strong>6 ay</strong> geçmeden, devir-teslim yapmadan veya izinsiz görevi terk ederek usulsüz çekilenler ise <strong>1 yıl</strong> geçmeden yeniden 657 4/A memuriyetine dönemezler. Olağanüstü hal veya devir-teslim yükümlülüğüne aykırı ağır hallerde 3 yıla veya ömür boyu yasağa varan hükümler bulunduğundan, istifa dilekçesi verilmeden önce mutlaka kurum personel şubesiyle yazılı onay süreci yürütülmelidir.</p>

<h2>5. Memurların Temel Ödev, Yasak ve Hakları</h2>
<p>Memuriyet statüsü güvenceli olmakla birlikte birtakım kanuni sınırlamalar da içerir. 657 sayılı Kanun uyarınca memurlar <strong>ticaret ve diğer kazanç getirici faaliyetlerde bulunamaz</strong> (şahıs şirketi kuramaz, esnaf siciline kayıt yaptıramaz; yalnızca anonim/limited şirketlerde yönetici olmamak kaydıyla ortaklık mümkündür), siyasi partilere üye olamaz ve greve katılamazlar. Buna karşılık yıllık izin, mazeret izni (evlilik, doğum, ölüm), hastalık/refakat izni, aylık ücret güvencesi ve sendika üyeliği hakları kanunla teminat altına alınmıştır. Güncel maaş kalemleri için <a href="/rehber/2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi/">2026 Memur Maaş Rehberi</a>’ni inceleyebilirsiniz.</p>
""",
        "faqs": [
            ("Taksirli suçlardan (örneğin trafik kazası) alınan ceza memuriyete engel midir?", "657 DMK md. 48/A-5 kasten işlenen suçlarda 1 yıl ve üzeri hapis cezasını engel sayar; taksirli suçlar kural olarak memuriyete engel değildir (ancak ehliyet gerektiren şoförlük gibi kadrolarda özel şartlara bakılır)."),
            ("Aday memurken KPSS ile başka bir kuruma atanabilir miyim?", "Aday memur başka kuruma naklen geçemez; ancak KPSS merkezi ataması veya kurum sınavıyla üst/farklı bir kadroyu kazanması halinde 657 m.97 bekleme süreleri (istifa sonrası 6 ay) ile kurum muvafakati hükümleri değerlendirilir."),
            ("Devlet memurluğuna girişte genel üst yaş sınırı var mı?", "657 sayılı Kanun’da genel bir üst yaş sınırı (65 yaş emeklilik sınırı hariç) yoktur; ancak özel kanunlarla zabıta/itfaiye (30 yaş) ve kariyer mesleklerde (35 yaş) sınır uygulanır."),
            ("Açıktan atanan memur ile merkezi atanan memur arasında hak farkı var mı?", "Hayır. Her ikisi de 657 4/A kadrolu devlet memuru statüsünde aynı maaş, izin ve özlük haklarına sahiptir."),
        ],
    },
    {
        "slug": "kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir",
        "title": "KPSS Şartsız Kamu Personeli ve İşçi Alımı Nasıl Yapılır? (2026 Rehberi)",
        "category": "REHBER",
        "category_label": "İstihdam Rehberi",
        "date": "2026-12-05",
        "date_formatted": "05 Aralık 2026",
        "meta_description": "KPSS puanı olmadan kamu kurumlarına nasıl girilir? İŞKUR sürekli işçi kuraları, belediye iştirak şirketleri, 375 bilişim ve akademik kadrolar rehberi.",
        "excerpt": "KPSS puanı bulunmayan adayların başvurabileceği İŞKUR 4/D daimi işçi alımları, belediye şirketleri, 375 KHK bilişim kadroları, MSB uzman erbaş ve akademik alımlar.",
        "body_html": """
<p>Kamu sektöründe görev almak isteyen pek çok aday, yalnızca yüksek KPSS puanıyla devlet kurumlarına girilebileceğini düşünmektedir. Oysa Türk kamu personel mevzuatında, <strong>KPSS puanı aranmaksızın</strong> her yıl on binlerce vatandaşın yasal ve resmi yollarla istihdam edildiği birden fazla alım kanalı mevcuttur.</p>

<h2>1. İŞKUR Üzerinden 4/D Sürekli (Daimi) Kamu İşçisi Alımları</h2>
<p>Sağlık Bakanlığı, Orman Genel Müdürlüğü (OGM), Devlet Su İşleri (DSİ), Karayolları (KGM), TCDD, üniversite hastaneleri ve belediyeler <strong>4857 sayılı İş Kanunu</strong> kapsamında sürekli işçi istihdam eder. Temizlik görevlisi, güvenlik görevlisi, klinik destek elemanı, şoför, elektrikçi, sıhhi tesisatçı, kaloriferci ve iş makinesi operatörü gibi kadrolarda <strong>KPSS şartı aranmaz</strong>.</p>
<ul>
  <li><strong>Noter Kurası Yöntemi:</strong> Başvurusu kabul edilen tüm adaylar arasından açık iş sayısının belirli katı (çoğunlukla 4 katı asil + 4 katı yedek) noter huzurunda çekilen kurayla belirlenir; bazı bakanlıklarda kura doğrudan asil atamayı belirler.</li>
  <li><strong>Başvuru Kanalı:</strong> İlanlar yalnızca 5 iş günü yayında kalır ve <code>esube.iskur.gov.tr</code>, e-Devlet veya ALO 170 hattı üzerinden yapılır.</li>
  <li><strong>Özlük Avantajı:</strong> Sürekli işçiler Toplu İş Sözleşmesi (TİS) zamlarının yanında 6772 sayılı Kanun uyarınca yılda <strong>52 günlük ilave tediye (ikramiye)</strong> alır.</li>
</ul>

<h2>2. Belediye İştirak Şirketleri (Kurum Dışı Kamu İşçi İlanları)</h2>
<p>Büyükşehir, il ve ilçe belediyelerinin iştirak şirketleri (İSPER, İSTAÇ, BELPA, İZENERJİ, BESAŞ vb.) tarafından yapılan personel alımlarında KPSS puanı aranmaz. Bu ilanlar İŞKUR’un <em>“Kurum Dışı Kamu İşçi Alım İlanları”</em> bölümünde yayımlanır ve başvuru süresi genellikle 3–7 gün arasındadır.</p>

<h2>3. 375 KHK Sözleşmeli Bilişim Personeli Alımları</h2>
<p>Bakanlıkların ve büyük kamu kurumlarının bilgi işlem genel müdürlükleri, <a href="/rehber/375-khk-sozlesmeli-bilisim-personeli-alim-ve-sinav-rehberi/">375 sayılı KHK Ek Madde 6</a> kapsamında yüksek ücretli bilişim personeli alır. Bu ilanlarda KPSS P3 puanı olmayan veya belgesini ibraz etmeyen adayların KPSS puanı yönetmelik gereği otomatik olarak <strong>70 kabul edilir</strong> ve değerlendirme %70 KPSS + %30 YDS puanıyla yapılır.</p>

<h2>4. Askeri Teminler (Sözleşmeli Er &amp; Uzman Erbaş) ve Akademik Kadrolar</h2>
<ul>
  <li><strong>MSB Sözleşmeli Er ve Uzman Erbaş Teminleri:</strong> Milli Savunma Bakanlığı ve Jandarma Genel Komutanlığı’nın bazı dönem uzman erbaş ve sözleşmeli er alımlarında KPSS puanı yerine ön sağlık, fiziki yeterlilik parkuru ve mülakat esas alınır.</li>
  <li><strong>Öğretim Üyesi Kadroları:</strong> Profesör, Doçent ve Doktor Öğretim Üyesi alımlarında KPSS şartı bulunmaz; değerlendirme akademik yayın, ALES/YDS ve jüri incelemesiyle yapılır.</li>
</ul>

<h2>5. KPSS Şartsız Alım Kanalları Karşılaştırması</h2>
<table>
  <thead>
    <tr>
      <th>Alım Kanalı</th>
      <th>Temel Seçim Yöntemi</th>
      <th>Öğrenim Alt Sınırı</th>
      <th>Kritik Şart</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>İŞKUR 4/D Sürekli İşçi</td>
      <td>Noter Kurası / Sözlü-Uygulama</td>
      <td>İlköğretim / Lise</td>
      <td>İlanda belirtilen il/ilçede ikamet şartı</td>
    </tr>
    <tr>
      <td>Belediye İştirak Şirketleri</td>
      <td>Başvuru + Mülakat</td>
      <td>İlköğretim – Lisans</td>
      <td>İkamet ve adli sicil temizliği</td>
    </tr>
    <tr>
      <td>375 KHK Bilişim</td>
      <td>%70 KPSS (veya 70) + %30 YDS + Sınav</td>
      <td>Lisans (Mühendislik/Bilişim)</td>
      <td>En az 3–5 yıl mesleki tecrübe + YDS</td>
    </tr>
    <tr>
      <td>Sözleşmeli Er / Uzman Erbaş</td>
      <td>FYT Parkuru + Sağlık + Mülakat</td>
      <td>İlköğretim / Lise</td>
      <td>Yaş sınırı (20–27) ve fiziki yeterlilik</td>
    </tr>
  </tbody>
</table>

<h2>6. Başvuruda Şansı Artıran Belgeler ve İŞKUR Kura İpuçları</h2>
<p>Özellikle İŞKUR sürekli işçi ve teknik destek alımlarında <strong>MYK Mesleki Yeterlilik Belgesi (6341)</strong>, <strong>Hijyen Belgesi (6229)</strong>, <strong>B/C/D Sınıfı Ehliyet + SRC (6555)</strong> ve <strong>Özel Güvenlik Kimlik Kartı (6217/6218)</strong> doğrudan başvuru ön koşulu olabilmektedir.</p>
<ul>
  <li><strong>Öncelikli Aday Statüsü:</strong> Engelli, eski hükümlü, TMY (Terörle Mücadelede Yararlanan) veya afetzede öncelik belgesine sahip adaylar kura listelerinde ayrı veya öncelikli kontenjanlarda değerlendirilir; İŞKUR kaydınızda bu statünüzün işli olduğundan emin olun.</li>
  <li><strong>Kura Çekimi Takibi:</strong> Noter kurası ilgili bakanlığın veya il müdürlüğünün resmi YouTube / web yayını üzerinden canlı yapılır; asil veya yedek olarak çıkan adaylar belgelerini genellikle 5–10 gün içinde şahsen teslim eder.</li>
  <li><strong>Çift İlan Kontrolü:</strong> Her gün <a href="/">Ana Sayfadaki KPSS'siz Alımlar filtresini</a> ve resmi İŞKUR e-Şube açık iş ilanlarını takip etmek, 5 günlük kısa başvuru penceresini kaçırmamanızı sağlar.</li>
</ul>

<h2>7. İŞKUR Başvuru Sonrası Evrak Teslimi ve Sınav Süreci</h2>
<p>Noter kurasında asil veya yedek olarak belirlenen adayların listesi, kura tarihinden itibaren birkaç gün içinde ilgili bakanlığın veya il müdürlüğünün internet sitesinde yayımlanır. Adaylara yalnızca tebligat yapılmaz; web sitesindeki duyuru tebligat yerine geçer. Listede adı çıkan adayların ilanda belirtilen son güne kadar kimlik, öğrenim belgesi, adli sicil, askerlik ve mesleki yeterlilik sertifikalarını elden teslim etmesi gerekir. Sözlü veya uygulamalı sınav öngörülen pozisyonlarda ise komisyon adayın mesleki deneyimini, iş sağlığı güvenliği bilgisini ve fiziki yeterliliğini değerlendirerek 100 üzerinden puanlama yapar.</p>
""",
        "faqs": [
            ("İlkokul veya ortaokul mezunları KPSS olmadan kamuya girebilir mi?", "Evet. İŞKUR 4/D sürekli işçi alımlarında (temizlik, bahçıvan, beden işçisi, şoför) ve MSB sözleşmeli er teminlerinde ilköğretim/ortaokul mezuniyetiyle başvuru yapılabilmektedir."),
            ("İŞKUR işçi alımlarında ikamet şartı nasıl kontrol edilir?", "Başvuru yaptığınız tarihteki MERNİS (Adrese Dayalı Nüfus Kayıt Sistemi) yerleşim yeri adresiniz esas alınır; ilan yayım tarihinden sonra adres taşıyanların başvuruları bazı kurumlarda geçersiz sayılabilir."),
            ("İŞKUR’da hem temizlik hem güvenlik kadrosuna aynı anda başvurabilir miyim?", "Aynı kurumun aynı tarihli birden fazla işçi ilanı varsa İŞKUR sistemi genellikle aday başına yalnızca 1 meslek koluna başvuruya izin verir."),
            ("4/D sürekli işçi kadroya geçirilen bir memur mudur?", "Hayır, 4/D statüsü 4857 sayılı İş Kanunu'na tabi daimi kamu işçisidir; ancak iş güvencesi çok yüksektir ve maaş artışları Toplu İş Sözleşmesi ile belirlenir."),
        ],
    },
    {
        "slug": "belediye-memur-ve-zabita-alimi-sartlari",
        "title": "Belediye Memur, Zabıta ve İtfaiye Eri Alımı Şartları ve Sınav Süreci",
        "category": "ATAMA_KADRO",
        "category_label": "Yerel Yönetimler",
        "date": "2026-12-04",
        "date_formatted": "04 Aralık 2026",
        "meta_description": "Belediye memur, zabıta memuru ve itfaiye eri alımlarında KPSS taban puanı, 30 yaş sınırı, boy-kilo ölçümü, C/B ehliyet ve uygulamalı parkur sınavı detayları.",
        "excerpt": "Mahalli İdareler Sınav Yönetmeliği kapsamında belediyelerin kadrolu 4/A memur, zabıta memuru ve itfaiye eri alımlarının tüm özel şartları ve sınav aşamaları.",
        "body_html": """
<p>Büyükşehir belediyeleri, il/ilçe belediyeleri ve bağlı kuruluşlar (İSKİ, ASKİ, EGO, İZSU, BUSKİ vb.), <strong>Mahalli İdarelere İlk Defa Atanacaklara Dair Sınav ve Atama Yönetmeliği</strong> uyarınca yıl boyunca 657 sayılı Kanun 4/A kapsamında doğrudan <strong>kadrolu devlet memuru</strong>, zabıta memuru, itfaiye eri, mühendis, mimar ve tahsildar alımı gerçekleştirir. Bu ilanlar sözleşmeli değil doğrudan 4/A kadrolu memuriyet sağladığı için adaylar arasında yüksek rağbet görür.</p>

<h2>1. Zabıta Memuru ve İtfaiye Eri Özel Şartları</h2>
<p>Belediyelerin üniformalı saha kadroları olan zabıta memurluğu ve itfaiye erliği için 657 DMK 48. madde genel şartlarına ek olarak yönetmelikte sayılan özel fiziksel ve yaş koşulları aranır:</p>
<ul>
  <li><strong>Yaş Sınırı:</strong> Sınavın yapıldığı tarihte <strong>30 yaşını doldurmamış olmak</strong> kesin zorunluluktur (bazı büyükşehir belediyelerinde aynı koşul sıkı gün/ay hesabıyla uygulanır).</li>
  <li><strong>Boy ve Kilo Şartı:</strong> Tartılma ve ölçülme aç karnına, soyunuk ve çıplak ayakla olmak kaydıyla; erkeklerde en az <strong>1.67 metre</strong>, kadınlarda en az <strong>1.60 metre</strong> boyunda olmak ve boyun 1 metreden fazla olan kısmı ile kilosu arasında <strong>(+,-) 10 kg’dan fazla fark bulunmamak</strong>. (Örneğin 1.75 m boyundaki bir adayın kilosu 65–85 kg aralığında olmalıdır.)</li>
  <li><strong>Sürücü Belgesi:</strong> Zabıta memurluğu alımlarında genellikle en az <strong>B sınıfı (6519)</strong>, itfaiye eri alımlarında ise itfaiye araçlarını kullanabilmek amacıyla en az <strong>C veya B sınıfı (6551/6519)</strong> sürücü belgesine sahip olmak istenir.</li>
  <li><strong>Sağlık (İtfaiye):</strong> Sağlık açısından kapalı mekan, dar alan ve yükseklik gibi fobisi olmamak kaydıyla itfaiye teşkilatının ağır çalışma şartlarına uygun bulunmak.</li>
</ul>

<h2>2. Belediye Kadroları KPSS Puanı ve 5 Katı Aday Kuralı</h2>
<p>Belediyeler kendi kadrolu alımlarında KPSS taban puanını genellikle <strong>55, 60, 65 veya 70</strong> olarak ilan eder. Başvurular tamamlandıktan sonra adaylar KPSS puanı en yüksek olandan başlanarak sıralanır ve her kadro için ilan edilen boş kontenjan sayısının <strong>5 katı aday</strong> sınava çağrılır.</p>
<table>
  <thead>
    <tr>
      <th>Kadro Türü</th>
      <th>Başvuru Şekli</th>
      <th>Sınav Aşamaları</th>
      <th>Puan Ağırlığı</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Zabıta Memuru</strong></td>
      <td>Şahsen (Boy-Kilo Ölçümü Nedeniyle)</td>
      <td>Sözlü Sınav + Uygulamalı Parkur</td>
      <td>%50 Sözlü + %50 Uygulamalı = Başarı Puanı (KPSS ile ort.)</td>
    </tr>
    <tr>
      <td><strong>İtfaiye Eri</strong></td>
      <td>Şahsen (Boy-Kilo Ölçümü Nedeniyle)</td>
      <td>Sözlü Sınav + Fiziksel Dayanıklılık Parkuru</td>
      <td>%40 Sözlü + %60 Uygulamalı (En az 60 baraj)</td>
    </tr>
    <tr>
      <td><strong>Belediye Memuru / Mühendis / VHKİ</strong></td>
      <td>Elektronik (e-Devlet / Kariyer Kapısı) veya Şahsen</td>
      <td>Sözlü Sınav (veya bazı unvanlarda Uygulama)</td>
      <td>%50 KPSS + %50 Sözlü Sınav Ortalaması</td>
    </tr>
  </tbody>
</table>

<h2>3. Başvuru Yeri ve Evrak Hatalarına Dikkat</h2>
<p>Zabıta memuru ve itfaiye eri alımlarında boy-kilo tespiti başvuru sırasında sağlık personeli gözetiminde yapıldığı için <strong>şahsen başvuru zorunludur</strong>; posta veya elektronik yolla yapılan başvurular kabul edilmez. Buna karşın belediye büro memuru, VHKİ, tahsildar ve mühendis alımlarında elektronik başvuru veya iadeli taahhütlü posta kabul edilebilir. Sözlü sınav konularında başarılı olmak için <a href="/rehber/kamu-mulakat-sinavi-hazirlik-ve-degerlendirme-kriterleri/">Kamu Mülakat Hazırlık Rehberi</a>’mizi inceleyebilirsiniz.</p>

<h2>4. Belediye İkamet, Parkur Hazırlığı ve KPSS Puanı Stratejisi</h2>
<p>Belediye kadrolu alımlarında nüfus kayıt veya ikamet şartı çoğu ilan için zorunlu değildir (yalnızca büyükşehir veya ilçe içi iştirak şirketleri ikamet ister). C sınıfı ehliyete sahip adaylar için itfaiye eri kadrolarında 5 katı sıralaması genellikle 65–72 KPSS bandına kadar düşebildiğinden ehliyet sınıfı büyük rekabet avantajı sağlar.</p>
<p><strong>Uygulamalı Parkura Hazırlık:</strong> Zabıta ve itfaiye parkurlarında sıçrama tahtası, lastik geçişi, ağırlık taşıma (örneğin 20–25 kg kum torbası), slalom koşusu, merdiven tırmanma ve şınav/mekik istasyonları saniyeyle ölçülür. İtfaiye eri alımlarında ayrıca 4 katlı kuleye tırmanma veya dar tünelden geçme etabı da bulunabilir. Başvuruyu şahsen yaptıktan sonra parkur sınavına kadar geçen 2–3 haftalık süreçte kronometreli kondisyon antrenmanı yapmak puanınızı belirgin şekilde yükseltir.</p>

<h2>5. Başvuru Öncesi Belediye Evrak Kontrolü</h2>
<p>Şahsen başvuru masasına giderken ilan metninde yayımlanan başvuru formunun çıktısı, kimlik fotokopisi, diploma/mezuniyet belgesi, KPSS sonuç belgesi, ehliyet fotokopisi ve 2–3 adet biyometrik fotoğraf mutlaka eksiksiz dosya halinde hazırlanmalıdır. İlan metninde sağlık beyanı veya ikametgâh isteniyorsa <a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet belgeleri rehberindeki</a> barkodlu PDF çıktılarını yanınızda götürmeniz yeterlidir.</p>

<h2>6. Zabıta ve İtfaiye Maaş, Vardiya ve Görev Hakları</h2>
<p>Belediye zabıta memurları ve itfaiye erleri 657 sayılı Kanun’un 4/A kadrosunda görev yaptıkları için yüksek iş güvencesine sahiptir ve standart memur maaşına ek olarak belediye meclisi kararıyla ödenen <strong>maktu fazla çalışma ücreti</strong> (mesai tazminatı) alırlar. Bu ek ödeme sayesinde aynı öğrenim düzeyindeki düz memurlara kıyasla aylık gelirleri belirgin ölçüde yüksektir. İtfaiye erleri genellikle 24 saat görev / 48 saat istirahat vardiya sistemiyle çalışırken zabıta birimleri belediyenin denetim programına göre vardiyalı görev yürütür.</p>
""",
        "faqs": [
            ("Belediye zabıta veya itfaiye memuru olunca başka belediyeye tayin istenebilir mi?", "Evet. Belediyeler 657 4/A kadrolu memur statüsünde atama yaptığı için asalet tasdikinden sonra muvafakat almak şartıyla diğer belediyelere veya bakanlıklara naklen geçiş mümkündür."),
            ("Zabıta alımında 30 yaş hesabı hangi tarihe göre yapılır?", "Mahalli İdareler Sınav Yönetmeliği gereği sözlü/uygulama sınavının yapıldığı tarihte 30 yaşını doldurmamış olmak esastır; ilan metninde doğum tarihi sınırı gün/ay/yıl olarak açıkça yazılır."),
            ("Aynı anda birden fazla belediyenin sınavına başvurabilir miyim?", "Evet, sınav tarihleri çakışmadığı sürece farklı belediyelerin ilanlarına ayrı ayrı şahsen başvuru yapabilirsiniz."),
            ("Belediye memur alımında sözlü sınav barajı kaç puandır?", "Sözlü ve uygulamalı sınav ortalamasından başarılı sayılmak için en az 60 puan alınması gerekir; ardından KPSS puanıyla aritmetik ortalaması alınarak asil liste belirlenir."),
        ],
    },
    {
        "slug": "universite-4b-personel-ve-akademik-kadro-basvuru-rehberi",
        "title": "Üniversite 4/B Sözleşmeli Personel ve Akademik Kadro Başvuru Rehberi",
        "category": "ATAMA_KADRO",
        "category_label": "Yükseköğretim",
        "date": "2026-12-03",
        "date_formatted": "03 Aralık 2026",
        "meta_description": "Devlet üniversiteleri 4/B büro, sağlık, destek personeli alımları ile Öğretim Görevlisi, Araştırma Görevlisi ve Dr. Öğretim Üyesi ilanlarına başvuru detayları.",
        "excerpt": "Devlet üniversitelerinin mülakatsız 4/B personel alımları ile ALES ve YDS şartlı akademik kadro süreçlerinin eksiksiz başvuru ve değerlendirme kılavuzu.",
        "body_html": """
<p>Türkiye genelindeki 120’yi aşkın devlet üniversitesi ve tıp fakültesi araştırma hastaneleri, Resmi Gazete ve Kariyer Kapısı üzerinden en düzenli kamu alımı gerçekleştiren kurumlardır. Üniversite istihdamı iki ana kulvara ayrılır: <strong>İdari / Sağlık / Destek 4/B Personel Alımları</strong> ve <strong>Akademik Kadro (2547 sayılı Kanun) Alımları</strong>.</p>

<h2>1. Üniversite 4/B İdari, Sağlık ve Destek Personeli Alımları</h2>
<p>Üniversiteler başta hemşire, ebe, sağlık teknikeri, büro personeli, teknisyen, koruma ve güvenlik görevlisi ile destek personeli (temizlik/şoför/kaloriferci) olmak üzere çok sayıda kadro için alım yapar. Bu ilanların tamamına yakını <strong>mülakatsız</strong> olup doğrudan KPSS puan sıralamasıyla asil ve yedek liste oluşturur.</p>
<ul>
  <li><strong>Başvuru Süresi ve Kanalı:</strong> Genellikle Resmi Gazete yayımından itibaren <strong>15 gün</strong> sürer. Son dönemde üniversitelerin büyük bölümü başvuruları yalnızca <a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı</a> veya kendi personel başvuru sistemi üzerinden online almaktadır.</li>
  <li><strong>Taban Puan Gerçeği:</strong> İlanlarda çoğunlukla 50, 55 veya 60 KPSS taban puanı yazsa da yerleşen son adayın puanı büro kadrolarında 78–84, hemşirelikte 66–74, destek personelinde 68–76 bandında gerçekleşmektedir.</li>
  <li><strong>3+1 Kadro Hakkı:</strong> Üniversite 4/B personeli de 7433 sayılı Kanun kapsamında 3 yılını doldurduğunda 4/A memur kadrosuna geçer. Ancak üniversitelerin başka şehirlerde birimi olmadığı için kadroya geçene kadar şehir değiştirme tayini imkânı bulunmaz.</li>
</ul>

<h2>2. Akademik Kadrolar (Araştırma Görevlisi &amp; Öğretim Görevlisi)</h2>
<p><em>Öğretim Üyesi Dışındaki Öğretim Elemanı Kadrolarına Yapılacak Atamalarda Uygulanacak Merkezi Sınav ile Giriş Sınavlarına İlişkin Usul ve Esaslar Hakkında Yönetmelik</em> çerçevesinde yürütülen alımlarda şu kriterler uygulanır:</p>
<table>
  <thead>
    <tr>
      <th>Kadro Unvanı</th>
      <th>ALES Şartı</th>
      <th>Yabancı Dil (YDS / YÖKDİL)</th>
      <th>Giriş Sınavı Daveti</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Araştırma Görevlisi</strong></td>
      <td>En az 70 Puan (ilgili alan)</td>
      <td>En az 50 Puan (Yabancı dille eğitimde 85)</td>
      <td>Kontenjanın 10 katı aday</td>
    </tr>
    <tr>
      <td><strong>Öğretim Görevlisi (Ders Verecek)</strong></td>
      <td>En az 70 Puan</td>
      <td>En az 50 (Bazı bölümlerde 80–85)</td>
      <td>Kontenjanın 10 katı aday</td>
    </tr>
    <tr>
      <td><strong>Öğretim Görevlisi (MYO Uygulamalı)</strong></td>
      <td>En az 70 Puan</td>
      <td>Yabancı Dil Muafiyeti (Özel alan hariç)</td>
      <td>Kontenjanın 10 katı aday</td>
    </tr>
    <tr>
      <td><strong>Dr. Öğr. Üyesi / Doç. / Prof.</strong></td>
      <td>ALES Aranmaz</td>
      <td>En az 55–65 (Doçentlik şartı)</td>
      <td>Jüri bilimsel dosya incelemesi</td>
    </tr>
  </tbody>
</table>

<h2>3. Akademik Ön Değerlendirme ve Nihai Puan Hesabı</h2>
<p>Araştırma ve Öğretim Görevlisi ilanlarında ilk aşama olan <strong>ön değerlendirmede</strong> adayların %60 ALES + %40 Yabancı Dil puanı toplanarak en yüksek puana sahip <strong>10 katı aday</strong> bilim/giriş sınavına davet edilir (MYO dil muafiyeti olan alanlarda ALES %70 + Lisans mezuniyet notu %30 esas alınır). Giriş sınavı sonrası nihai başarı puanı ise <strong>%30 ALES + %30 Lisans Mezuniyet Notu + %10 Yabancı Dil + %30 Giriş Sınavı</strong> formülüyle hesaplanır.</p>

<h2>4. Üniversite Başvurularında Sık Yapılan Hatalar</h2>
<ol>
  <li><strong>Onaysız Transkript:</strong> Akademik başvurularda lisans mezuniyet notu 4’lük ve 100’lük sistemde YÖK dönüşüm tablosuna göre değerlendirilir; e-Devlet’ten barkodlu transkript yüklenmelidir.</li>
  <li><strong>Tek Pozisyon Kısıtı:</strong> Aynı üniversitenin aynı ilandaki birden fazla 4/B veya akademik kadrosuna başvuru yapıldığında her iki başvuru da geçersiz sayılır.</li>
  <li><strong>50/D ve 33/A Farkı:</strong> Araştırma görevlisi alımlarında artık temel atama statüsü 50/d (lisansüstü eğitime bağlı) ve 33/a (kadroya geçiş kriterli) şartlarına göre ilan metninde belirtilir; ilanı bu açıdan kontrol edin.</li>
  <li><strong>4/B Yedek Sırası Takibi:</strong> Pek çok aday aynı anda birden fazla üniversite hastanesine veya büro ilanına başvurduğu için asil kazananların önemli bir bölümü evrak teslimine gitmez. Kurum web sitelerindeki 1., 2. ve 3. yedek çağrı listelerini 2 ay boyunca düzenli takip etmek atama şansını ciddi ölçüde artırır.</li>
</ol>

<h2>5. Örnek Hesaplama: Araştırma Görevlisi Ön Değerlendirme Puanı</h2>
<p>Örneğin ALES puanı <strong>82</strong>, YÖKDİL puanı <strong>75</strong> olan bir aday için ön değerlendirme puanı şöyle hesaplanır: <code>(82 × 0,60) + (75 × 0,40) = 49,20 + 30,00 = 79,20</code>. Aday bu puanla ilgili üniversitenin ilanındaki kontenjanın 10 katı aday arasına girerse, yazılı/bilim sınavına davet edilir.</p>

<h2>6. Üniversite 4/B ve Akademik İlan Takibinde Pratik İpuçları</h2>
<p>Resmi Gazete’de aynı gün 10 ila 15 farklı üniversitenin ilanı eşzamanlı yayımlanabildiği için son başvuru tarihlerini takvime işlemek büyük önem taşır. Özellikle üniversite hastanelerinin hemşire, ebe ve sağlık teknikeri alımlarında çok sayıda yedek yerleştiğinden, ilk açıklanan listede asil olamasanız dahi kurumun personel daire başkanlığı duyurularını düzenli kontrol etmeniz gerekir. Ayrıca üniversite 4/B alımlarında sözleşme imzalanmadan önce istenen sağlık kurulu raporu ve mal bildirimi evraklarını hazır tutmak göreve başlama süresini kısaltır. Sözleşmeli 4/B personelin kadro ve tayin hakları için <a href="/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/">4/B Kadroya Geçiş Rehberi</a>’ni inceleyebilirsiniz.</p>
""",
        "faqs": [
            ("Üniversite 4/B sözleşmeli alımlarında KPSS taban puanı kaçtır?", "Çoğu üniversite ilanında başvuru alt sınırı 50 veya 60 KPSS puanıdır; ancak yerleştirme mülakatsız yüksek puandan düşüğe sıralamayla yapıldığı için fiili taban puanlar 70–84 bandında oluşur."),
            ("Araştırma görevlisi ilanına yüksek lisans öğrencisiyken başvurabilir miyim?", "Evet, Araştırma Görevlisi kadrolarında ilgili alanda tezli yüksek lisans, doktora veya sanatta yeterlik öğrencisi olma şartı standarttır (35 yaşını doldurmamış olma şartı da aranır)."),
            ("Vakıf üniversitelerinin Resmi Gazete ilanları kamu memurluğu mudur?", "Hayır. Vakıf üniversiteleri 4857 sayılı İş Kanunu ve özel hukuk sözleşmesiyle akademik personel alır; devlet memuru veya 4/B kamu statüsü sağlamaz."),
            ("Üniversite 4/B sonuçlarında yedek listeden atanma ihtimali nedir?", "Çok yüksektir. Pek çok aday aynı anda birden fazla üniversiteye başvurduğu için asil kazananların %25–40'ı evrak teslim etmemekte ve sıra yedek adaylara geçmektedir."),
        ],
    },
    {
        "slug": "sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin",
        "title": "Sözleşmeli Personelden Kadroya Geçiş, Tayin ve Özlük Hakları Rehberi",
        "category": "MEVZUAT_MAAS",
        "category_label": "Özlük Hakları",
        "date": "2026-12-02",
        "date_formatted": "02 Aralık 2026",
        "meta_description": "3+1 sistemiyle 4/B sözleşmeli personelden 4/A memur kadrosuna geçiş, yıllık izin devri, becayiş, eş durumu tayini ve görevde yükselme hakları.",
        "excerpt": "7433 sayılı Kanun sonrası 4/B sözleşmeli personelin 3+1 kadroya geçiş takvimi, eş durumu tayin şartları, becayiş ve 4/A ile özlük hakları karşılaştırması.",
        "body_html": """
<p>Kamu kurumlarına 657 sayılı Kanun’un 4/B maddesi kapsamında sözleşmeli olarak atanan adayların göreve başladıktan sonra en çok araştırdığı konular; <strong>kadroya geçiş süresi</strong>, <strong>tayin (yer değişikliği) imkânları</strong>, <strong>yıllık izin hakları</strong> ve kadrolu memurlarla arasındaki özlük farklarıdır. 7433 sayılı Kanun ile 4/B rejimi geçici bir uygulama olmaktan çıkıp kalıcı <strong>3+1 kadro modeline</strong> kavuşmuştur.</p>

<h2>1. 3+1 Sistemi Nasıl İşler ve Şartları Nelerdir?</h2>
<p>657 sayılı Kanun’a eklenen Ek Geçici ve kalıcı düzenlemeler uyarınca, 28 Kasım 2022 sonrasında 4/B sözleşmeli personel pozisyonlarında göreve başlayan personel aynı kurumda <strong>3 yıl fiilen görev yaptıktan</strong> sonra, yazılı talebi üzerine bulunduğu yerdeki <strong>657 4/A memur kadrosuna</strong> atanır.</p>
<ul>
  <li><strong>Başvuru Süresi:</strong> 3 yıllık hizmet süresinin dolduğu tarihten itibaren <strong>30 gün içinde</strong> kuruma yazılı dilekçe verilmesi gerekir.</li>
  <li><strong>+1 Yıl Yerinde Çalışma Şartı:</strong> 4/A kadrosuna geçirilen personel, can güvenliği ve sağlık mazeretleri hariç olmak üzere <strong>1 yıl süreyle</strong> başka bir yere atanamaz.</li>
  <li><strong>Dördüncü Yılın Sonu:</strong> Toplam 3+1 = 4 yıl tamamlandığında personel diğer kadrolu memurlarla eşit olarak kurum içi tayin ve kurumlar arası nakil hakkına kavuşur.</li>
</ul>

<h2>2. 4/B Sözleşmeli Dönemde Tayin ve Becayiş İmkânları</h2>
<p>İlk 3 yıllık sözleşmeli dönemde yer değişikliği imkanları kadrolu memurlara kıyasla daha sınırlıdır; ancak tamamen kapalı değildir:</p>
<table>
  <thead>
    <tr>
      <th>Yer Değişikliği Türü</th>
      <th>Bakanlık / Taşra 4/B</th>
      <th>Üniversite 4/B</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Eş Durumu Tayini</strong></td>
      <td>Eşin kamu personeli olması + başka ilde birim ve boş pozisyon bulunması + en az 1 yıl fiili hizmet şartıyla mümkün</td>
      <td>Başka ilde şube olmadığı için mümkün değildir (kadroya geçip muvafakat alınması gerekir)</td>
    </tr>
    <tr>
      <td><strong>Becayiş (Karşılıklı Yer Değiştirme)</strong></td>
      <td>Aynı kurumda, aynı unvan ve hizmet sınıfında, aynı pozisyondaki iki personel kurum onayıyla yapabilir</td>
      <td>Aynı üniversitenin farklı kampüsleri dışında il dışı becayiş mümkün değildir</td>
    </tr>
    <tr>
      <td><strong>Sağlık &amp; Can Güvenliği</strong></td>
      <td>Tam teşekküllü sağlık kurulu raporu veya resmi can güvenliği belgesi ile öncelikli değerlendirilir</td>
      <td>Kurum içi birim değişikliği yapılır; il dışı için diğer kuruma nakil süreci gerekir</td>
    </tr>
  </tbody>
</table>

<h2>3. Yıllık İzin, Doğum İzni, Askerlik ve Ücretsiz İzin Hakları</h2>
<ul>
  <li><strong>Yıllık İzin Devri Farkı:</strong> Hizmet süresi 1–10 yıl arası olanlara 20 gün, 10 yıldan fazla olanlara 30 gün yıllık izin verilir. Ancak 4/B sözleşmeli dönemde o yıl içinde kullanılmayan izinler <strong>ertesi yıla devretmez ve yanar</strong>. 4/A kadrosuna geçildiğinde bir önceki yılın kullanılmayan izni sonraki yıla devreder.</li>
  <li><strong>Görevde Yükselme ve Unvan Değişikliği:</strong> 4/B sözleşmeli personel görevde yükselme sınavlarına giremez; 4/A kadrosuna geçtikten sonra ilgili şartları taşıyarak şef, müdür veya unvan değişikliği (mühendis/tekniker vb.) sınavlarına başvurabilir.</li>
  <li><strong>Askerlik ve Doğum İzni:</strong> Sözleşmeli personel askerlik sebebiyle sözleşmesini feshedip askere giderse, terhisten itibaren 30 gün içinde başvurması halinde kurumunca yeniden pozisyonuna başlatılır (sözleşmeli dönemde ücretsiz izin süresi ve doğum sonrası haklar Esaslar çerçevesinde korunur).</li>
</ul>

<h2>4. Kadroya Geçişte Maaş, Derece-Kademe ve Yedek/Asil Takvimi</h2>
<p>Kadroya geçirilen 4/B personelin sözleşmeli olarak geçirdiği 3 yıllık hizmet süresi, kazanılmış hak aylık derece ve kademesinde değerlendirilir (örneğin 9/1’den başlaması gereken bir lisans mezunu 3 yılın sonunda 8/1 derecesine ilerletilerek kadroya geçirilir). Sosyal güvenlik statüsü 5510 4/a (SSK)’dan 5510 4/c (Kamu Görevlisi)’ye döner; böylece yıl ortasında vergi dilimi kaynaklı net maaş erimesi 4/A skalasına göre dengelenir.</p>

<h2>5. Sözleşmeli Personel İstifası ve Unvan Değişikliği Pratik Örneği</h2>
<p>Örneğin bir devlet üniversitesinde lise mezunu (P94) 4/B Destek Personeli olarak görev yaparken açıköğretim ön lisans veya lisans mühendislik diploması alan bir personel, KPSS P93 veya P3 puanıyla başka bir bakanlığın 4/B Tekniker veya 4/B Mühendis ilanını kazandığında <strong>1 yıl bekleme cezasına takılmaz</strong>; çünkü yeni pozisyonu mevcut görevinden farklı ve öğrenim yoluyla ihraz edilmiş bir mesleki unvandır. Ancak aynı destek personeli unvanıyla başka şehrin üniversitesine geçmek isterse 1 yıl kısıtı devreye girer.</p>

<h2>6. Kadroya Geçiş Sonrası Kurum İçi Yükselme ve Emeklilik</h2>
<p>3+1 yıl sonrasında 4/A memur kadrosuna geçen personel, hizmet süresi ve öğrenim şartlarını karşıladığı ölçüde kurumların açtığı <strong>Görevde Yükselme (Şef, Şube Müdürü)</strong> ve <strong>Unvan Değişikliği (Mühendis, Tekniker, Avukat)</strong> sınavlarına katılma hakkı elde eder. Ayrıca sözleşmeli dönemde iş sonu tazminatına esas alınan yıllar kadroya geçişle birlikte memuriyet emekli ikramiyesi ve hizmet birleştirmesinde korunur. Kadroya geçiş dilekçesini 30 günlük süre içinde teslim etmek ve atama kararnamesi gelene kadar görev başında kalmak hak kaybı yaşanmaması açısından belirleyicidir. Detaylı ücret karşılaştırmaları için <a href="/rehber/2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi/">Maaş Hesaplama Rehberi</a>’ni inceleyebilirsiniz.</p>
""",
        "faqs": [
            ("4/B’den 4/A kadroya geçerken KPSS puanına tekrar bakılır mı?", "Hayır. 3+1 sistemi kapsamında kadroya geçiş tamamen hizmet süresine (3 yıl fiili çalışma) dayalı bir hak olup tekrar KPSS veya mülakat şartı aranmaz."),
            ("Ücretsiz izin veya askerlik süresi 3 yıllık kadroya geçiş hesabına sayılır mı?", "Hayır. Kanun '3 yıl fiilen görev yapma' şartı aradığı için askerlik, aylıksız/ücretsiz doğum izni gibi fiili çalışmanın kesildiği süreler 3 yıllık hesabın tamamlanmasını erteler."),
            ("4/B sözleşmeliyken KPSS ile başka kuruma geçersem 3 yıl sürem sıfırlanır mı?", "Yeni bir 4/B pozisyonuna unvan değişikliğiyle geçerseniz yeni kurumda sözleşme süresi yeniden başlar; 4/A memur kadrosuna geçerseniz zaten doğrudan kadrolu memur olursunuz."),
            ("4/B personel iş sonu tazminatı alabilir mi?", "Emeklilik, ölüm veya en az 2 yıl çalışıp askerlik/yaş haddi/kurum feshi gibi haklı sebeplerle ayrılan sözleşmeli personele brüt sözleşme ücreti üzerinden iş sonu tazminatı ödenir."),
        ],
    },
    {
        "slug": "kamu-mulakat-sinavi-hazirlik-ve-degerlendirme-kriterleri",
        "title": "Kamu Mülakat (Sözlü Sınav) Hazırlık ve Değerlendirme Kriterleri",
        "category": "REHBER",
        "category_label": "Sınav Hazırlık",
        "date": "2026-12-01",
        "date_formatted": "01 Aralık 2026",
        "meta_description": "Kamu kurumu sözlü mülakatlarında hangi sorular sorulur? 100 puanlık resmi değerlendirme kriterleri, komisyon tutanağı, giyim ve etkili sunum stratejileri.",
        "excerpt": "Bakanlık, adliye, belediye ve uzman yardımcılığı sözlü sınavlarında komisyonun puanlama kriterleri, en sık sorulan alan soruları ve başarılı mülakat hazırlık rehberi.",
        "body_html": """
<p>KPSS puan sıralamasıyla sözlü sınava çağrılmaya hak kazanan adaylar için atamayı belirleyen son eşik <strong>kurum sözlü sınavıdır (mülakat)</strong>. Adayların bir kısmı mülakat sürecinin tamamen öngörülemez olduğunu düşünse de, kamu kurumlarındaki sözlü sınavlar ilgili bakanlık veya mahalli idare yönetmelikleriyle belirlenmiş <strong>100 tam puanlık standart kriterler</strong> üzerinden tutanakla puanlanır.</p>

<h2>1. Resmi 100 Puanlık Değerlendirme Dağılımı</h2>
<p>Bakanlıkların merkez/taşra sınav yönetmelikleri ve Adalet/İçişleri/Belediye sözlü sınav komisyonlarında puanlama şu 5 temel başlıkta yapılır:</p>
<table>
  <thead>
    <tr>
      <th>Değerlendirme Kriteri</th>
      <th>Puan Ağırlığı</th>
      <th>Komisyon Neyi Ölçer?</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Mesleki ve Alan Bilgisi</strong></td>
      <td>50 Puan</td>
      <td>657 DMK, T.C. Anayasası, kurum teşkilat mevzuatı ve kadroya özel teknik/hukuki sorular</td>
    </tr>
    <tr>
      <td><strong>Kavrama, Özetleme ve İfade Yeteneği</strong></td>
      <td>10 Puan</td>
      <td>Sorulan soruyu dağıtmadan, doğru Türkçe ve mantıksal bütünlükle özetleyebilme</td>
    </tr>
    <tr>
      <td><strong>Liyakat, Temsil Kabiliyeti ve Davranış</strong></td>
      <td>10 Puan</td>
      <td>Devlet memurluğu vakarı, diksiyon, göz teması, stres yönetimi ve etik yaklaşım</td>
    </tr>
    <tr>
      <td><strong>Genel Yetenek ve Genel Kültür</strong></td>
      <td>15 Puan</td>
      <td>Türkiye coğrafyası, Atatürk İlkeleri ve İnkılap Tarihi, güncel ekonomik/kamu gelişmeleri</td>
    </tr>
    <tr>
      <td><strong>Bilimsel ve Teknolojik Gelişmelere Açıklık</strong></td>
      <td>15 Puan</td>
      <td>e-Devlet dönüşümü, yapay zekâ/dijitalleşme ve kamu hizmetlerinde verimlilik farkındalığı</td>
    </tr>
  </tbody>
</table>

<h2>2. Sık Çıkan Mevzuat ve Kurum Soruları</h2>
<ul>
  <li><strong>T.C. Anayasası:</strong> Yasama-yürütme-yargı organları, temel hak ve ödevler, Anayasa Mahkemesi ve Danıştay görevleri, 1982 Anayasası değiştirilemez maddeleri (İlk 4 madde).</li>
  <li><strong>657 Sayılı Devlet Memurları Kanunu:</strong> Memurların ödev ve sorumlulukları, disiplin cezaları (uyarma, kınama, aylıktan kesme, kademe ilerlemesinin durdurulması, devlet memurluğundan çıkarma), yıllık izin süreleri.</li>
  <li><strong>Kuruma Özgü Teşkilat Bilgisi:</strong> 1 sayılı Cumhurbaşkanlığı Kararnamesi uyarınca başvurulan bakanlığın birimleri, bağlı/ilgili kuruluşları ve son 1 yılda hayata geçirdiği dijital projeler.</li>
</ul>

<h2>3. Komisyon Önünde Başarı Getiren 6 Altın Kural</h2>
<ol>
  <li><strong>İçeri Girerken Denge ve Saygı:</strong> Kapıyı vurup onay aldıktan sonra sakin adımlarla girin, komisyona başınızla saygı selamı verip oturmanız söylendiğinde oturun.</li>
  <li><strong>Kılık Kıyafet Standardı:</strong> Erkeklerde koyu renk takım elbise/gömlek/kravat; kadınlarda sade, abartıdan ve yoğun aksesuardan uzak resmi takım tercih edilmelidir.</li>
  <li><strong>Kura Zarfı Tekniği:</strong> Zarfı çekip soruyu okuduktan sonra acele etmeyin; 3–4 saniye zihninizde giriş–gelişme–sonuç sıralaması kurup net cümlelerle başlayın.</li>
  <li><strong>Bilmediğiniz Soruda Dürüstlük:</strong> Alakasız tahmin yürütmek yerine <em>“Sayın komisyon, bu sorunun detayını şu an net hatırlayamıyorum; ancak görevime başlamam halinde ilk inceleyeceğim mevzuat konusu olacaktır”</em> demek puan kaybını sınırlar.</li>
  <li><strong>Neden Bu Kurum Sorusuna Hazırlık:</strong> Kurumun misyonunu bilerek kendi bölüm ve sertifika yetkinliğinizin kuruma katacağı somut değeri vurgulayın.</li>
  <li><strong>Başarı Barajını Hesaplayın:</strong> Sözlü sınavda başarılı sayılmak için komisyon üyelerinin verdiği puanların aritmetik ortalamasının en az <strong>70 puan</strong> (bazı belediye sınavlarında 60 puan) olması şarttır.</li>
</ol>

<h2>4. Sözlü Sınavda Sıkça Gelen Örnek Sorular ve Cevap İskeleti</h2>
<p>Mülakatlarda adaylara hem bilgi hem de muhakeme ölçen şu soru kalıpları sıklıkla yöneltilir:</p>
<ul>
  <li><strong>“Kendinizden ve eğitim/deneyim geçmişinizden kısaca bahseder misiniz?”</strong> — 45–60 saniyede mezuniyetinizi, staj/iş tecrübelerinizi ve bu kadroya neden uygun olduğunuzu özetleyin; gereksiz aile/özel hayat detayına girmeyin.</li>
  <li><strong>“657 sayılı Kanun’a göre memurlara verilen disiplin cezaları nelerdir?”</strong> — En hafiften en ağıra sıralayın: <em>Uyarma, Kınama, Aylıktan Kesme, Kademe İlerlemesinin Durdurulması, Devlet Memurluğundan Çıkarma</em>.</li>
  <li><strong>“Kamu hizmetinde dijitalleşmenin (e-Devlet / Kariyer Kapısı) faydaları nelerdir?”</strong> — Şeffaflık, bürokrasinin azalması, zaman/maliyet tasarrufu ve erişilebilirlik başlıklarıyla yanıtlayın.</li>
</ul>

<h2>5. Mülakat Sonucuna İtiraz ve Yargı Denetimi</h2>
<p>Sınav sonuçlarının ilanından itibaren ilan metninde belirtilen sürede (genellikle 5–7 iş günü) komisyona yazılı maddi hata veya değerlendirme itirazı yapılabilir. Danıştay içtihatlarına göre sözlü sınavlarda komisyon üyelerinin her bir kriter için ayrı ayrı puan vermesi ve puanlamanın somut gerekçe/tutanakla kayıt altına alınması zorunludur.</p>

<h2>6. Son 48 Saat Mülakat Hazırlık Kontrol Listesi</h2>
<p>Mülakat tarihinizden iki gün önce kurumun son faaliyet raporunu ve teşkilat şemasını gözden geçirin, kimlik ve sınav giriş belgenizin çıktısını dosya içine yerleştirin, ulaşım rotasını ve sabah trafik payını önceden hesaplayın. Sınav sabahı ses tonunuzu ve nefes ritminizi sakin tutarak her soruda önce doğrudan yanıtı verip ardından kısa bir mevzuat veya uygulama örneğiyle cevabınızı desteklemeniz komisyon nezdinde profesyonel bir izlenim bırakır. Kurum içi güncel duyuruları ve yeni mevzuat değişikliklerini son hafta düzenli okumak güncel sorulara hızlı refleks vermenizi sağlar.</p>
<p>Sözlü sınav salonuna girerken yanınıza cep telefonu, akıllı saat veya elektronik cihaz almamanız güvenlik kontrolünde vakit kaybını önler. Soruyu yanlış anladığınızı düşünürseniz kibar bir ifadeyle komisyon başkanından soruyu tekrarlamasını rica etmekten çekinmeyin; doğru anlaşılmış bir soruya kısa ve yapılandırılmış yanıt vermek, ezbere ve dağınık anlatımdan her zaman daha yüksek puan getirir. Çıkışta teşekkür edip dosyayı düzenli bırakarak ayrılmak temsil kabiliyeti notunu olumlu destekler. Güncel mevzuat hazırlığı için <a href="/rehber/657-devlet-memurlari-kanunu-genel-basvuru-sartlari/">657 DMK Madde 48 Rehberi</a> ve <a href="/rehber/belediye-memur-ve-zabita-alimi-sartlari/">Belediye Sınav Süreci</a> rehberlerimizden yararlanabilirsiniz.</p>
""",
        "faqs": [
            ("Kamu mülakatlarında komisyon kaç kişiden oluşur?", "Genellikle kurum birim amirleri veya insan kaynakları yöneticilerinden oluşan 1 başkan ve 2 veya 4 üyeden (toplam 3 ya da 5 kişi) oluşur; nihai puan üyelerin verdiği puanların aritmetik ortalamasıdır."),
            ("Mülakat kaç dakika sürer?", "Büro/Zabıt Katibi/İKM gibi genel alımlarda ortalama 5–10 dakika; A Grubu uzman yardımcılığı ve müfettişlik sınavlarında 20–35 dakika sürebilir."),
            ("Mülakatta KPSS puanının etkisi tamamen ortadan kalkar mı?", "Hayır. Çoğu kurumda nihai atama listesi (%50 KPSS + %50 Mülakat) veya KPSS barajını geçip mülakat sırasına göre belirlenir; yüksek KPSS puanı her zaman ciddi avantaj sağlar."),
            ("Sözlü sınava girerken yanımızda hangi belgeleri götürmeliyiz?", "T.C. Kimlik Kartı (veya geçerli pasaport) ile kurumun web sitesinde yayımlanan Sınav Giriş Belgesi zorunludur; kalem/kağıt komisyon masasında bulunur."),
        ],
    },
    {
        "slug": "e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi",
        "title": "Kamu Personeli Başvurularında İstenen Belgeler Kontrol Listesi (e-Devlet)",
        "category": "REHBER",
        "category_label": "Başvuru Kontrol",
        "date": "2026-11-30",
        "date_formatted": "30 Kasım 2026",
        "meta_description": "Kamu alım ilanlarına başvururken e-Devlet’ten alınabilecek barkodlu belgeler: Adli sicil, mezuniyet, SGK hizmet dökümü, askerlik ve ikametgah kontrol listesi.",
        "excerpt": "Başvuru ve atama aşamasında adaylardan istenen tüm resmi belgelerin e-Devlet üzerinden barkodlu olarak nasıl alınacağını ve sık yapılan evrak hatalarını gösteren kontrol listesi.",
        "body_html": """
<p>Kamu personeli alımlarında her yıl binlerce adayın başvurusu, KPSS puanı yeterli olmasına rağmen yalnızca <strong>eksik, tarihsiz veya barkodsuz belge</strong> yüklenmesi sebebiyle komisyon tarafından elenmektedir. Günümüzde başvuruların ve atama evraklarının büyük bölümü <strong>e-Devlet Kapısı</strong> üzerinden saniyeler içinde ve tamamen ücretsiz olarak alınabilmektedir.</p>

<h2>1. Başvuru Aşamasında e-Devlet’ten Alınan Temel Belgeler</h2>
<p>Kariyer Kapısı veya kurum başvuru portallarına belge yüklerken mutlaka belgenin sağ üst veya alt köşesinde <strong>Karekod / Barkod ve Doğrulama Kodu</strong> bulunduğundan emin olun. Tarayıcıdan “Yazdır &gt; PDF Olarak Kaydet” yerine doğrudan e-Devlet’in <em>“Dosyayı İndir”</em> butonunu kullanın.</p>
<table>
  <thead>
    <tr>
      <th>Belge Adı</th>
      <th>e-Devlet Hizmet Adı</th>
      <th>Seçim ve Dikkat Edilecek Nokta</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Mezuniyet Belgesi</strong></td>
      <td>Yükseköğretim Mezun Belgesi Sorgulama / MEB Lise</td>
      <td>Barkodlu PDF indirin; yurt dışı mezunuysanız YÖK Denklik belgesini ayrıca ekleyin.</td>
    </tr>
    <tr>
      <td><strong>KPSS / YDS Sonuç Belgesi</strong></td>
      <td>ÖSYM Sonuç Açıklama Sistemi (ais.osym.gov.tr)</td>
      <td>Altta yer alan ÖSYM doğrulama kodu kesilmeden tam sayfa PDF kaydedin.</td>
    </tr>
    <tr>
      <td><strong>SGK Tescil ve Hizmet Dökümü</strong></td>
      <td>SGK Tescil ve Hizmet Dökümü / İşyeri Unvan Listesi</td>
      <td>Deneyim şartlı ilanlarda mutlaka <strong>“İşyeri Unvan Listesi”</strong> ve meslek (ISCO) kodunu içeren detaylı dökümü seçin.</td>
    </tr>
    <tr>
      <td><strong>Adli Sicil Kaydı</strong></td>
      <td>Adli Sicil Kaydı Sorgulama (Adalet Bakanlığı)</td>
      <td>Kurum Türü: <em>“Resmi”</em>, Belgenin Verileceği Neden: <em>“Devlet Memuriyeti”</em> seçin.</td>
    </tr>
    <tr>
      <td><strong>Askerlik Durum Belgesi</strong></td>
      <td>Askerlik Durum Belgesi Sorgulama (MSB)</td>
      <td>Son başvuru tarihinden en fazla 15–30 gün önce üretilmiş güncel tarihli PDF olmalı.</td>
    </tr>
    <tr>
      <td><strong>Yerleşim Yeri (İkametgâh)</strong></td>
      <td>Yerleşim Yeri (İkametgah) ve Diğer Adres Belgesi</td>
      <td>İŞKUR sürekli işçi ve il özel şartlı alımlarda il/ilçe kaydı kontrol edilir.</td>
    </tr>
  </tbody>
</table>

<h2>2. Mesleki Deneyim ve Sertifikalar Nasıl Kanıtlanır?</h2>
<ul>
  <li><strong>Tecrübe Şartı (1–5 Yıl Deneyim):</strong> Yalnızca özgeçmişe yazılan beyan geçerli kabul edilmez. Çalışılan şirketten alınan <em>“... tarihleri arasında ... görevinde çalışmıştır”</em> ibareli imzalı/kaşeli çalışma belgesi ile birlikte e-Devlet’ten alınan barkodlu <strong>SGK Hizmet Dökümü</strong> birlikte tek PDF’te sunulmalıdır.</li>
  <li><strong>6225 Bilgisayar Sertifikası Muafiyeti:</strong> Bilişim bölümü mezunu değilseniz ancak üniversitede en az 2 dönem bilgisayar dersi aldıysanız, okulunuzdan onaylı <strong>transkript</strong> belgenizde bu dersleri işaretleyerek yüklemeniz gerekir.</li>
  <li><strong>Ehliyet, SRC ve ÖGG Kartı:</strong> Sürücü belgesi ve Özel Güvenlik Kimlik Kartı yüklenirken mutlaka <strong>önlü ve arkalı</strong> yüzleri okunaklı şekilde tek bir PDF dosyasında birleştirilmelidir.</li>
</ul>

<h2>3. Atama (Yerleşme) Sonrası Kurumun İsteyeceği Ek Evraklar</h2>
<p>Asil olarak yerleşmeye hak kazandığınızda ilgili kurum web sitesinden yayımlanacak duyuruda (genellikle 15 gün teslim süresi verilerek) şu ek belgeler istenir:</p>
<ol>
  <li><strong>Sağlık Kurulu Raporu / Tek Hekim Raporu:</strong> İlanda <em>“Tam teşekküllü devlet hastanesinden sağlık kurulu raporu”</em> yazıyorsa aile hekiminden alınan rapor kabul edilmez; heyet raporu şarttır.</li>
  <li><strong>Mal Bildirimi Beyannamesi:</strong> 3628 sayılı Kanun gereğince kapalı zarf içinde verilir (kurumun web sitesinden matbu form indirilir).</li>
  <li><strong>Güvenlik Soruşturması / Arşiv Araştırması Formu:</strong> Bilgisayar ortamında doldurulup imzalanmış 2 nüsha form (<a href="/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/">7315 sayılı Kanun detayları</a>).</li>
  <li><strong>Biyometrik Vesikalık Fotoğraf:</strong> Son 6 ay içinde çekilmiş 4 veya 6 adet biyometrik fotoğraf.</li>
</ol>

<h2>4. Evrak Yüklerken En Sık Yapılan 5 Teknik Hata ve Çözümü</h2>
<ol>
  <li><strong>Dosya Boyutu Sınırı:</strong> Kariyer Kapısı ve üniversite portalları genellikle dosya başına 2 MB veya 5 MB sınırı koyar; taramaları 150 DPI siyah-beyaz/gri tonlamada kaydederseniz yazılar net kalır ve dosya boyutu 500 KB’ın altında kalır.</li>
  <li><strong>Şifreli veya Bozuk PDF:</strong> Bazı banka/kurum belgeleri şifreli inebilir; yüklemeden önce belgeyi mutlaka boş bir tarayıcı sekmesinde açıp sayfa sayfa kontrol edin.</li>
  <li><strong>Tarihi Geçmiş Belge:</strong> Askerlik durum belgesi, adli sicil ve ikametgâh kayıtları başvuru tarihinden en fazla 15–30 gün önce üretilmiş olmalıdır.</li>
  <li><strong>Ekran Görüntüsü Yüklemek:</strong> Telefonla ekran fotoğrafı çekip JPEG yüklemek yerine mutlaka e-Devlet’in kendi PDF indirme çıktısını kullanın.</li>
  <li><strong>Eksik Ön/Arka Yüz:</strong> Sürücü belgesi ve ÖGG kimlik kartlarında yalnızca ön yüz yüklenmesi geçersiz sayılır; iki yüz aynı sayfada birleştirilmelidir.</li>
</ol>
<p>Tüm belgelerinizi <a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı Başvuru Rehberi</a>’ndeki dosya kurallarına göre ilan açılmadan önce tek bir “Kamu Evraklarım” klasöründe hazır bulundurmanız son gün stresini ortadan kaldırır.</p>

<h2>5. Farklı Alım Kanallarına Göre Evrak Teslim Zamanlaması</h2>
<p>ÖSYM Merkezi Yerleştirme tercihlerinde başvuru anında sisteme hiç belge yüklenmez; tüm belgeler yerleştirme açıklandıktan sonra atandığınız kuruma fiziken teslim edilir. Buna karşın Kariyer Kapısı ve üniversite 4/B ilanlarında ön değerlendirme doğrudan sisteme yüklediğiniz PDF’ler üzerinden yapıldığı için tek bir eksik belge (örneğin barkodsuz transkript veya eksik SGK dökümü) sıralamaya girmenize rağmen başvurunuzun reddedilmesine yol açar. İŞKUR 4/D işçi alımlarında ise önce kuraya katılınır, yalnızca kura sonucunda adı çıkan adaylar belgelerini kuruma sunar.</p>
""",
        "faqs": [
            ("e-Devlet’ten alınan barkodlu belgelerde ıslak imza gerekir mi?", "Hayır. e-Devlet üzerinden üretilen karekodlu/barkodlu PDF belgeler 5070 sayılı Kanun ve ilgili yönetmelikler gereği resmi geçerliliğe sahiptir; noter veya kurum onayı gerektirmez."),
            ("SGK hizmet dökümü olarak 'Tüm SGK Dökümü' mü yoksa 'İşyeri Unvan Listesi' mi yüklenmeli?", "Mesleki deneyim süresi istenen ilanlarda kesinlikle 'SGK Tescil ve Hizmet Dökümü / İşyeri Unvan Listesi (Barkodlu)' seçilmelidir; aksi halde hangi firmada hangi meslek koduyla çalışıldığı görünmez."),
            ("Transkriptim İngilizce ise başvuru kabul edilir mi?", "Türkçe veya çift dilli resmi transkript esastır; yalnızca yabancı dildeki belgeler için yeminli tercüme veya üniversiteden Türkçe onaylı örnek istenebilir."),
            ("Askerlik şubesinden belge almam gerekiyor mu?", "Hayır. e-Devlet üzerinde MSB Askerlik Durum Belgesi Sorgulama ekranından alınan güncel barkodlu PDF tüm kamu kurumlarında geçerlidir."),
        ],
    },
    {
        "slug": "2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi",
        "title": "2026 Memur ve Sözleşmeli Personel Maaş Kalemleri ve Kesintiler Rehberi",
        "category": "MEVZUAT_MAAS",
        "category_label": "Maaş & Özlük",
        "date": "2026-11-29",
        "date_formatted": "29 Kasım 2026",
        "meta_description": "2026 devlet memuru ve 4/B sözleşmeli personel maaşı nasıl hesaplanır? Gösterge, ek gösterge, taban aylık, aile yardımı, vergi dilimi ve SGK kesintileri.",
        "excerpt": "657 4/A memur ve 4/B sözleşmeli personel maaşını oluşturan tüm yasal kalemler, Ocak-Temmuz enflasyon farkı mekanizması ve yıl içi gelir vergisi dilimi etkileri.",
        "body_html": """
<p>Kamu sektörüne atanmaya hazırlanan adaylar için kadro tercihlerinde en önemli karşılaştırma ölçütlerinden biri aylık ücret yapısı ve kesintilerdir. Türkiye’de devlet memurlarının (4/A), sözleşmeli personelin (4/B) ve KİT personelinin (399 KHK) maaşları her yıl <strong>Ocak ve Temmuz</strong> aylarında toplu sözleşme artış oranı ile 6 aylık TÜFE enflasyon farkı eklenerek güncellenir.</p>

<h2>1. 657 4/A Devlet Memuru Maaşını Oluşturan Temel Kalemler</h2>
<p>Memur bordrosu tek bir sabit tutardan değil, kanunla tanımlanmış bileşenlerin memur aylık katsayısıyla çarpılmasından oluşur:</p>
<ul>
  <li><strong>Gösterge ve Ek Gösterge Aylığı:</strong> Öğrenim durumu, derece-kademe ve unvana (örneğin 3600 ek gösterge düzenlemesi sonrası pek çok lisans kadrosu) karşılık gelen gösterge puanının memur aylık katsayısıyla çarpımıdır.</li>
  <li><strong>Taban Aylık ve Kıdem Aylığı:</strong> Her memura ödenen sabit taban aylık ile her fiili hizmet yılı (25 yıla kadar) için eklenen kıdem aylığıdır.</li>
  <li><strong>Özel Hizmet Tazminatı ve Ek Ödeme (666 KHK):</strong> Hizmet sınıfına (GİH, THS, SHS, Avukatlık vb.) ve unvana göre değişen, maaşın en büyük dilimini oluşturan unsurdur. Mühendis, avukat, hekim ve hemşire tazminat oranları genel idari hizmetlerden daha yüksektir.</li>
  <li><strong>Yan Ödeme (İş Güçlüğü / Risk Zammı):</strong> Görev yapılan yer ve işin tehlike/sorumluluk derecesine göre ödenir.</li>
  <li><strong>Aile ve Çocuk Yardımı:</strong> Çalışmayan eş ve çocuklar (0–6 yaş arası iki kat) için gelir ve damga vergisinden muaf olarak ödenir.</li>
  <li><strong>Yabancı Dil Tazminatı:</strong> YDS veya e-YDS’den en az 70 (C düzeyi), 80 (B düzeyi) veya 90 (A düzeyi) puan alıp dil bilgisinden kurumunda yararlanılan personele ek ödeme yapılır.</li>
</ul>

<h2>2. 4/A, 4/B ve 399 KİT Maaş Yapılarının Karşılaştırması</h2>
<table>
  <thead>
    <tr>
      <th>Özellik</th>
      <th>657 / 4-A Kadrolu Memur</th>
      <th>657 / 4-B Sözleşmeli</th>
      <th>399 KHK (KİT Sözleşmeli)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>SGK Statüsü</strong></td>
      <td>5510 / 4-c (Kamu Görevlisi)</td>
      <td>5510 / 4-a (SSK İşçi Statüsü Primi)</td>
      <td>5510 / 4-c (Kamu Görevlisi)</td>
    </tr>
    <tr>
      <td><strong>Gelir Vergisi Matrahı</strong></td>
      <td>Sadece gösterge+taban+kıdem üzerinden (az kesinti)</td>
      <td>Brüt sözleşme ücreti üzerinden (yıl ortası erken %20/%27 dilimi)</td>
      <td>Temel ücret + başarı/kıdem + ek tazminatlar</td>
    </tr>
    <tr>
      <td><strong>Aile/Çocuk &amp; Seyyanen</strong></td>
      <td>Tam yararlanır</td>
      <td>Eş ve çocuk yardımı alır</td>
      <td>Tam yararlanır + kurum ek ödemeleri</td>
    </tr>
    <tr>
      <td><strong>Maaş Seviyesi (Aynı Unvan)</strong></td>
      <td>Standart Referans (100 birim)</td>
      <td>%92–97 bandı (vergi dilimine göre)</td>
      <td>%115–145 bandı (kurum ve havacılık/enerji primine göre)</td>
    </tr>
  </tbody>
</table>

<h2>3. Yıl İçinde Maaşlar Neden Değişir? (Gelir Vergisi Dilimi Etkisi)</h2>
<p>Memur ve sözleşmeli personelin brüt maaşı Ocak’tan Haziran’a değişmez; ancak kümülatif gelir vergisi matrahı yükseldikçe maaşın asgari ücreti aşan kısmı sırasıyla <strong>%15, %20 ve %27</strong> vergi dilimlerine girer. Özellikle 4/B sözleşmeli personelde SGK primi 4/a üzerinden kesildiği ve vergi matrahı daha yüksek hesaplandığı için Mayıs–Haziran aylarından itibaren net maaşta 4/A memura kıyasla hafif bir düşüş hissedilebilir. 3 yıl sonunda <a href="/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/">4/A kadrosuna geçildiğinde</a> bordro tamamen memur rejimine döner.</p>

<h2>4. Asgari Ücret Vergi İstisnası, BES ve Örnek Bordro Mantığı</h2>
<p>Tüm kamu çalışanlarının aylık gelirlerinin asgari ücrete tekabül eden kısmı gelir ve damga vergisinden istisnadır. Bu istisna sayesinde özellikle bekar veya çocuksuz yeni memurların net maaşında her ay belirgin bir vergi iadesi avantajı korunur. Ayrıca ilk kez işe başlayan 45 yaş altı personel otomatik Bireysel Emeklilik Sistemi’ne (BES) dahil edilir (%3 kesinti); isteyen personel ilk 2 ay içinde cayma hakkını kullanarak o güne kadar kesilen tutarı iade alabilir.</p>
<p><strong>Sendika Üyeliği ve Toplu Sözleşme İkramiyesi:</strong> Kamu görevlileri sendikalarına üye olan memur ve 4/B sözleşmeli personel, toplu sözleşme dönemlerinde belirlenen sendika ikramiyesinden yararlanır. Yüksek maaşlı KİT seçenekleri ve başarı ücreti farkları için <a href="/rehber/kit-399-khk-sozlesmeli-personel-maas-ve-atama-rehberi/">399 KİT Sözleşmeli Personel Rehberi</a>’mizi, 4/D işçi ilave tediye hakları için ise <a href="/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/">KPSS Şartsız &amp; 4/D İşçi Rehberi</a>’ni inceleyebilirsiniz.</p>

<h2>5. Emeklilik Kesintileri ve Hizmet Süresi Hesabı</h2>
<p>2008 Ekim sonrasında ilk kez kamu görevine başlayan tüm 4/A, 4/B ve 399 KİT çalışanları <strong>5510 sayılı Sosyal Sigortalar ve Genel Sağlık Sigortası Kanunu</strong> kapsamındadır. 4/A ve 399 KİT personelinde %9 emeklilik keseneği + %5 GSS işçi payı uygulanırken, 4/B’de %9 uzun vadeli sigorta + %5 GSS + %1 işsizlik sigortası kesintisi yapılır. Bu nedenle unvan seçimi yaparken brüt tutar kadar statü kesintilerini de göz önünde bulundurmak gerekir. Ayrıca lisans veya yüksek lisans mezuniyetinin derece-kademeye intibak ettirilmesi ve varsa askerlik borçlanması hizmet yılı hesabında belirleyici olur. Kendi KPSS puanınıza göre hedefleyebileceğiniz unvanları <a href="/araclar/kpss-puan-hesaplama/">KPSS Hesaplama Aracı</a> ile değerlendirebilirsiniz.</p>
""",
        "faqs": [
            ("Mühendis veya memur olarak 4/B başlarsam 4/A kadroluyla aynı maaşı mı alırım?", "Yıl başında net maaşlar birbirine çok yakındır; ancak 4/B’de SGK primi 4/a statüsünde kesildiği ve vergi matrahı daha yüksek işlediği için yılın ikinci yarısında 4/A’ya göre sınırlı bir net fark oluşabilir."),
            ("YDS tazminatı almak için puanın kaç olması gerekir?", "375 sayılı KHK kapsamında yabancı dil tazminatı alabilmek için YDS/e-YDS'den en az C düzeyi (70–79 puan) almak ve kurumda dil bilgisinden fiilen yararlanılıyor olmak gerekir."),
            ("Memur maaşları ayın kaçında yatar?", "657 4/A kadrolu memurlar ve 4/B sözleşmeli personelin maaşları her ayın 15’inde peşin olarak ödenir; yalnızca 4/D kamu işçileri çalıştıkları ayın sonunda maaş alır."),
            ("Seyyanen zam ve enflasyon farkı 4/B ile 4/D’ye de yansır mı?", "Ocak ve Temmuz toplu sözleşme artışları ile enflasyon farkları 4/A ve 4/B personelin tümüne eşit oranda uygulanır; 4/D işçilerin zam oranları ise kendi Toplu İş Sözleşmesi dönemlerine göre işler."),
        ],
    },
    # --- 4 YENİ DERİN EVERGREEN REHBER (TOPLAM 16 REHBER) ---
    {
        "slug": "kit-399-khk-sozlesmeli-personel-maas-ve-atama-rehberi",
        "title": "KİT (399 Sayılı KHK) Sözleşmeli Personel Alım Şartları, Maaş ve Atama Rehberi",
        "category": "MEVZUAT_MAAS",
        "category_label": "KİT & Özlük",
        "date": "2026-12-12",
        "date_formatted": "12 Aralık 2026",
        "meta_description": "399 sayılı KHK kapsamında DHMİ, TEİAŞ, TCDD, TMO, BOTAŞ ve Eti Maden sözleşmeli personel alımları, mülakatsız ÖSYM ataması, maaş yapısı ve 4/B farkları.",
        "excerpt": "Merkezi atamaların en çok tercih edilen yüksek maaşlı KİT (399 KHK II Sayılı Cetvel) kadrolarının başvuru şartları, YDS etkisi, kurum ek ödemeleri ve özlük hakları.",
        "body_html": """
<p>ÖSYM Merkezi Yerleştirme (KPSS-2026/1 ve KPSS-2026/2) kılavuzlarında adayların en yüksek puanlarla tercih ettiği kadroların başında <strong>399 sayılı Kanun Hükmünde Kararname</strong> (II Sayılı Cetvel) kapsamındaki Kamu İktisadi Teşebbüsü (KİT) sözleşmeli pozisyonları gelir. Devlet Hava Meydanları İşletmesi (DHMİ), TEİAŞ, TCDD, TCDD Taşımacılık, Eti Maden, TMO, Et ve Süt Kurumu, EÜAŞ ve ÇAYKUR bu statüde personel istihdam eder.</p>

<div class="callout-box">
  <div class="callout-box-title">Neden Adaylar Öncelikle 399 KİT Kadrolarını Hedefliyor?</div>
  <ul>
    <li>Atamaların tamamına yakını <strong>mülakatsız</strong> olarak doğrudan ÖSYM merkezi yerleştirme puanıyla yapılır.</li>
    <li>4/B sözleşmeli personelden tamamen farklı bir hukuki rejimdir; <strong>4/B 1 yıl istifa bekleme cezasına tabi değildir</strong>.</li>
    <li>Havacılık tazminatı (DHMİ), enerji/maden/demiryolu ek ödemeleri ve başarı ücreti nedeniyle standart 657 4/A memuriyetin üzerinde gelir imkânı sunar.</li>
  </ul>
</div>

<h2>1. 399 Sayılı KHK Pozisyonlarına Kimler Başvurabilir?</h2>
<p>KİT pozisyonları genel olarak <a href="/rehber/kpss-puan-turleri-p3-p93-p94-hangi-kadrolar/">KPSS B Grubu</a> puanlarıyla (Lisans P3, Ön Lisans P93, Ortaöğretim P94) ve ÖSYM merkezi tercih kılavuzu üzerinden doldurulur. Her pozisyonun karşısında aranan 4 haneli ÖSYM mezuniyet nitelik kodu ve varsa özel şartlar (YDS düzeyi, B/C sınıfı sürücü belgesi, vardiyalı çalışma şartı 7300, seyahat 7257) yer alır.</p>
<p>Örneğin <strong>DHMİ Apron Memuru / AIM Memuru / ARFF Memuru</strong> kadrolarında çoğunlukla YDS’den en az C veya D düzeyi (60–70 puan) ile sürücü belgesi şartı aranırken; <strong>TEİAŞ ve EÜAŞ Mühendis</strong> kadrolarında arazi/seyahat şartı (7257) öne çıkar.</p>

<h2>2. 399 KİT vs. 657 4/B vs. 657 4/A Karşılaştırması</h2>
<table>
  <thead>
    <tr>
      <th>Özellik</th>
      <th>399 KHK (KİT Sözleşmeli)</th>
      <th>657 / 4-B Sözleşmeli</th>
      <th>657 / 4-A Kadrolu Memur</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Atama Şekli</strong></td>
      <td>ÖSYM Merkezi (Mülakatsız)</td>
      <td>Kariyer Kapısı / Kurum İlanı</td>
      <td>ÖSYM Merkezi veya Belediye</td>
    </tr>
    <tr>
      <td><strong>4/B 1 Yıl İstifa Yasağı</strong></td>
      <td>Uygulanmaz</td>
      <td>Uygulanır (Fesih sonrası 1 yıl)</td>
      <td>Md. 97 istifa kuralları</td>
    </tr>
    <tr>
      <td><strong>Başarı Ücreti (Sicil)</strong></td>
      <td>Var (Temel ücretin %8’ine kadar)</td>
      <td>Yok</td>
      <td>Yok</td>
    </tr>
    <tr>
      <td><strong>Kadroya Geçiş (3+1)</strong></td>
      <td>Kapsam dışı (Zaten kadro karşılığı güvenceli sözleşme)</td>
      <td>3+1 yıl sonrası 4/A kadro</td>
      <td>Doğrudan kadrolu</td>
    </tr>
  </tbody>
</table>

<h2>3. KİT Maaş Sistemi Nasıl Hesaplanır? (Temel + Kıdem + Başarı Ücreti)</h2>
<p>399 KHK II Sayılı Cetvel personelinin aylık brüt ücreti üç ana unsurdan oluşur: <strong>Temel Ücret</strong> (5 grup üzerinden belirlenir), <strong>Başarı Ücreti</strong> (yıl sonu değerlendirme notuna göre %2 ila %8 eklenir) ve <strong>Kıdem Ücreti</strong>. Bunların üzerine DHMİ’de Avrupa Hava Seyrüsefer Emniyeti Teşkilatı (EUROCONTROL) kaynaklı havacılık tazminatı, enerji KİT’lerinde arazi/vadi/tehlike tazminatları eklendiğinde özellikle mühendis, tekniker ve hava trafik/AIM personelinin maaşları kamu ortalamasının belirgin şekilde üzerine çıkar.</p>

<h2>4. KİT’te Tayin, Görevde Yükselme ve Başka Kuruma Geçiş</h2>
<p>KİT personelinin en güçlü yönlerinden biri de kurum içi bölge müdürlükleri (örneğin TEİAŞ 22 bölge, TCDD 8 bölge, TMO tüm Türkiye şubeleri) arasında eş durumu, sağlık ve hizmet puanı/ihtiyaca bağlı yer değişikliği imkanlarının açık olmasıdır. Ancak bir KİT’ten başka bir bakanlığa (örneğin DHMİ’den Adalet Bakanlığı’na) 399 statüsüyle doğrudan nakil yapılamaz; kurumlar arası geçiş için KPSS ile yeni bir kadroya atanmak veya kurum muvafakat mevzuatındaki özel hükümleri beklemek gerekir.</p>

<h2>5. Hangi KİT Kurumları ÖSYM Merkezi Atamada En Çok Alım Yapar?</h2>
<ul>
  <li><strong>DHMİ (Devlet Hava Meydanları İşletmesi):</strong> ARFF memuru (itfaiyeci), apron memuru, asistan hava trafik kontrolörü (AIM) ve teknik kadrolar; yüksek havacılık tazminatı nedeniyle en yüksek puanla kapatan KİT’tir.</li>
  <li><strong>TEİAŞ ve EÜAŞ:</strong> Elektrik-elektronik mühendisi, makine mühendisi ve elektrik teknikeri kadrolarıyla teknik bölümler için her dönem düzenli alım yapar.</li>
  <li><strong>TCDD ve TCDD Taşımacılık A.Ş.:</strong> Raylı sistemler tekniker/makinist kadroları ile mühendis ve memur pozisyonları öne çıkar.</li>
  <li><strong>TMO, Eti Maden ve ÇAYKUR:</strong> Ziraat, gıda, maden, kimya mühendisliği ile İİBF ve büro kadrolarında Anadolu illerinde nispeten daha erişilebilir puanlarla yerleşme fırsatı sunar.</li>
</ul>

<h2>6. Adaylar İçin Stratejik Tavsiye ve KİT Göreve Başlama Süreci</h2>
<p>Yüksek bir B Grubu KPSS puanı (85+) hedefliyorsanız ve özellikle İİBF veya Mühendislik mezunuyorsanız, mutlaka <strong>KPSS P3 ile birlikte YDS’den en az 60–70 puan (7101/7103)</strong> almanız önerilir. YDS C şartı aranan DHMİ ve Eti Maden kadrolarında taban puan, YDS şartı olmayan kadrolara kıyasla 2–4 puan daha aşağıda kalabilmektedir. Yerleştirme açıklandıktan sonra KİT’lerde atama ve arşiv araştırması süreci ortalama 30–50 gün içinde tamamlanıp aday göreve başlatılır; göreve başlangıçta sözleşme imzalanır ve 6 aylık deneme/adaylık dönemi uygulanır. Tüm merkezi tercih taktikleri için <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Merkezi Atama Tercih Stratejisi</a> rehberimizi okuyabilirsiniz.</p>
""",
        "faqs": [
            ("4/B sözleşmeli olarak çalışırken KPSS puanımla 399 KİT pozisyonuna atanabilir miyim?", "Evet. 399 KHK pozisyonları 4/B statüsünde olmadığı için 1 yıl bekleme cezasına takılmazsınız; yerleştirme sonucunuzla istifa edip doğrudan KİT’te göreve başlayabilirsiniz."),
            ("KİT personeli işten çıkarılabilir mi?", "399 sayılı KHK personelinin sözleşmesi her yıl otomatik yenilenir; disiplin suçları veya yasal emeklilik halleri dışında görevine son verilmesi söz konusu değildir, iş güvencesi fiilen 4/A memuriyetle aynı düzeydedir."),
            ("399 KİT pozisyonlarında 3+1 kadroya geçiş var mıdır?", "Hayır, 399 KHK personeli zaten 'kadro karşılığı sözleşmeli' ve 5510/4-c emekli sandığı iştirakçisi olduğu için 7433 sayılı Kanun’daki 4/B dönüşüm kapsamına dahil edilmemiştir."),
            ("KİT alımlarında mülakat yapılıyor mu?", "KİT’lerin memur, mühendis, tekniker, avukat ve büro personeli alımlarının tamamına yakını ÖSYM merkezi yerleştirmesiyle mülakatsız yapılır."),
        ],
    },
    {
        "slug": "osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari",
        "title": "ÖSYM Merkezi Atama Tercih Stratejisi ve Nitelik Kodları Nasıl Okunur?",
        "category": "SINAV_KPSS",
        "category_label": "Tercih Stratejisi",
        "date": "2026-12-11",
        "date_formatted": "11 Aralık 2026",
        "meta_description": "KPSS-2026/1 ve 2026/2 ÖSYM merkezi yerleştirme tercihleri nasıl yapılır? 30 tercih hakkı stratejisi, 4001/3001/2001, 6225, 6519 ve nitelik kodları okuma rehberi.",
        "excerpt": "ÖSYM AİS üzerinden yapılan mülakatsız merkezi atama tercihlerinde 30 kodlu tercih sıralaması, ÖSYM nitelik kodlarını doğru okuma ve ölü tercih tuzağından kaçınma stratejileri.",
        "body_html": """
<p>Yılda iki kez (Temmuz ve Aralık aylarında) ÖSYM tarafından yayımlanan <strong>KPSS Merkezi Yerleştirme Tercih Kılavuzları</strong> (örneğin KPSS-2026/1 ve KPSS-2026/2), mülakatsız, torpilsiz ve yalnızca KPSS puan üstünlüğü esasıyla kamu personeli olunabilen en şeffaf süreçtir. Adaylara tanınan <strong>30 tercih hakkının</strong> stratejik kullanılması, puanı 82–86 bandında olan bir adayın yerleşmesini ya da açıkta kalmasını doğrudan belirler.</p>

<h2>1. ÖSYM Nitelik Kodları Sistemi Nasıl Çalışır?</h2>
<p>ÖSYM tercih tablolarında her kadronun sağında virgülle ayrılmış 4 haneli kodlar yer alır. Bu kodların mantığını çözmek geçersiz tercihi (atamanız yapılsa dahi evrak tesliminde iptal edilmesini) önler:</p>
<table>
  <thead>
    <tr>
      <th>Kod Aralığı</th>
      <th>Anlamı</th>
      <th>Örnek Kodlar ve Açıklamaları</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>2xxx</strong></td>
      <td>Ortaöğretim (Lise) Mezuniyet Kodları</td>
      <td><strong>2001:</strong> Herhangi bir lise | <strong>2023:</strong> Elektrik-Elektronik | <strong>2061:</strong> Büro Yönetimi</td>
    </tr>
    <tr>
      <td><strong>3xxx</strong></td>
      <td>Ön Lisans (MYO) Mezuniyet Kodları</td>
      <td><strong>3001:</strong> Herhangi bir ön lisans | <strong>3173:</strong> Muhasebe | <strong>3249:</strong> Bilgisayar Programcılığı</td>
    </tr>
    <tr>
      <td><strong>4xxx</strong></td>
      <td>Lisans (4 Yıllık) Mezuniyet Kodları</td>
      <td><strong>4001:</strong> Herhangi bir lisans | <strong>4421:</strong> İktisat | <strong>4431:</strong> İşletme | <strong>4531:</strong> Bilgisayar Müh.</td>
    </tr>
    <tr>
      <td><strong>6xxx</strong></td>
      <td>Sertifika &amp; Sürücü Belgesi Şartları</td>
      <td><strong>6225:</strong> MEB Bilgisayar İşletmenliği | <strong>6519:</strong> B Ehliyet | <strong>6217:</strong> Silahsız ÖGG</td>
    </tr>
    <tr>
      <td><strong>7xxx / 1xxx</strong></td>
      <td>Dil, Özel Şart ve Cinsiyet Kodları</td>
      <td><strong>7101/7103:</strong> YDS D/C | <strong>7225:</strong> Güvenlik Sor. | <strong>7257:</strong> Seyahat | <strong>1101/1103:</strong> Erkek/Kadın</td>
    </tr>
  </tbody>
</table>

<h2>2. VEYA / VE Mantığı: Kodların Birlikte Sağlanması</h2>
<p>Tercih tablosunda bir satırda <code>4421, 4431, 4453</code> şeklinde birden fazla <strong>mezuniyet kodu</strong> varsa bunlar arasında <strong>VEYA</strong> ilişkisi vardır (bu bölümlerden birinden mezun olmanız yeterlidir). Ancak mezuniyet kodunun yanında <code>6225</code> veya <code>7103</code> gibi bir <strong>sertifika/dil kodu</strong> varsa aralarında <strong>VE</strong> ilişkisi bulunur; yani hem mezuniyet şartını hem de tüm 6xxx/7xxx özel şartlarını birlikte taşımanız zorunludur.</p>

<h2>3. 30 Tercih Sıralaması İçin Altın Sepet Modeli</h2>
<p>Tercih listesi oluşturulurken ÖSYM sistemi adayın ilk tercihinden başlar ve puanının yettiği <strong>en üst sıradaki</strong> kadroya yerleştirme yapar. Bu nedenle listeyi "kesin gelir" diye puanı düşük yerleri başa yazarak değil, <strong>istek sırasına göre</strong> ve şu 3 katmanlı sepet dağılımıyla kurmak en verimli yaklaşımdır:</p>
<ol>
  <li><strong>1–6. Sıralar (Hedef / Yüksek Puanlı Kadrolar):</strong> Kendi ilinizdeki KİT (399), yüksek maaşlı kurum veya taban puanı puanınızın 1–3 puan üzerinde olan hayal kadrolar.</li>
  <li><strong>7–20. Sıralar (Gerçekçi Denge Bandı):</strong> Önceki atama dönemlerinde puanınıza yakın veya +/- 1,5 puan aralığında kapatmış bölüm özel kodlu (4001/3001 dışı) kadrolar.</li>
  <li><strong>21–30. Sıralar (Güvenli Liman / Emniyet Şeridi):</strong> Taban puanı puanınızın 2–5 puan altında kalması beklenen taşra veya doğu/anadolu kadroları (yalnızca gerçekten gidip çalışacağınız şehirleri yazın!).</li>
</ol>

<h2>4. Adayların Düştüğü 3 Büyük Tercih Hatası</h2>
<ul>
  <li><strong>Gidilmeyecek Şehri Yazmak:</strong> Merkezi atamada yerleştirildiğiniz anda (gitmeseniz bile) mevcut KPSS puanınız yanar ve <strong>aynı puanla sonraki merkezi yerleştirmelere bir daha başvuramazsınız</strong>!</li>
  <li><strong>6225 Muafiyetini Yanlış Yorumlamak:</strong> Bilgisayar mühendisliği (4531) ve programcılığı (3249) mezunları ile üniversitede 2 dönem zorunlu bilgisayar dersi alanlar 6225’ten muaftır. Ancak transkriptinizde bilgisayar dersi yoksa ve sertifikanız son başvuru gününe kadar onaylanmamışsa 6225 kodlu kadro tercih edilmemelidir.</li>
  <li><strong>4001/3001 Tuzağı:</strong> Tüm lisanslara açık 4001 ve tüm ön lisanslara açık 3001 kadrolarının taban puanı her zaman bölüm özel kodlarına (örneğin 4431 İşletme veya 4661 İnşaat Müh.) göre 4–8 puan daha yüksek kapanır.</li>
</ul>
<h2>5. Merkezi Yerleştirme Sonrası Evrak Teslimi ve Göreve Başlama</h2>
<p>ÖSYM tercih sonuçları açıklandıktan sonra yerleşme hakkı kazanan adayların <strong>ayrıca yeniden ÖSYM’ye başvurması gerekmez</strong>; atama işlemlerini kazandığınız kamu kurumunun Personel / İnsan Kaynakları Genel Müdürlüğü yürütür. Kurumun resmi web sitesinde yayımlanacak evrak teslim duyurusunda genellikle <strong>15 gün</strong> içinde diploma aslı/barkodlu örneği, sağlık kurulu raporu, güvenlik soruşturması formu ve mal bildirimini elden ya da posta ile ulaştırmanız istenir.</p>
<p>Kurum güvenlik soruşturmasını/arşiv araştırmasını tamamladıktan sonra atama kararnameniz onaylanır ve tebligat adresinize gönderilir. Kendi puan türünüzü hesaplamak için <a href="/araclar/kpss-puan-hesaplama/">KPSS Hesaplama Robotu</a>’nu, KİT maaş ve statü haklarını kıyaslamak için <a href="/rehber/kit-399-khk-sozlesmeli-personel-maas-ve-atama-rehberi/">399 KİT Rehberi</a>’ni inceleyebilirsiniz.</p>

<h2>6. Örnek Tercih Senaryosu: 84,50 Puanlı İİBF Mezunu</h2>
<p>Örneğin İşletme (4431) mezunu, 84,50 KPSS P3 puanı olan ve 6225 bilgisayar sertifikası bulunan bir aday 30 tercihlik sepetinin ilk 8 sırasına 399 KİT memur/uzman kadrolarını, 9–22. sıralarına Gelir İdaresi veya SGK taşra VHKİ/memur kadrolarını, son 8 sırasına ise taşra üniversite ve tapu/nüfus VHKİ kadrolarını yazmalıdır. Aynı aday 6225 sertifikası olmadan 6225 isteyen bir satırı tercih ederse yerleştirme sistemde görünse dahi kurum atamasını iptal edeceğinden puanı boşa yanar.</p>
""",
        "faqs": [
            ("Merkezi atamada tercih ettiğim kadroya yerleşip gitmezsem puanım yanar mı?", "Evet. ÖSYM merkezi yerleştirmesinde herhangi bir kadroya yerleştirilen aday, göreve başlamasa dahi aynı KPSS puanıyla sonraki merkezi yerleştirme dönemlerinde tekrar tercih yapamaz."),
            ("4001 kodu ne anlama gelir ve neden puanı yüksektir?", "4001, 'Herhangi bir lisans programından mezun olmak' demektir. Türkiye’deki tüm 4 yıllık fakülte mezunları başvurabildiği için rekabet çok yüksektir ve taban puan genellikle 87–92 bandına çıkar."),
            ("KPSS merkezi atama tercih ücreti ne kadardır?", "Tercih bildirim işlemi sonrasında adayların ÖSYM’nin belirlediği yerleştirme ücretini (ÖSYM Ödemeler sistemi veya anlaşmalı bankalar üzerinden) süresi içinde yatırması zorunludur; ücret ödenmezse tercihler geçersiz sayılır."),
            ("ÖSYM merkezi atama için ayrıca mülakat yapılır mı?", "Hayır. KPSS/1 ve KPSS/2 merkezi yerleştirmelerinde mülakat yoktur; yerleşen adaylar doğrudan güvenlik soruşturması/arşiv araştırması ve evrak teslimiyle göreve başlar."),
        ],
    },
    {
        "slug": "375-khk-sozlesmeli-bilisim-personeli-alim-ve-sinav-rehberi",
        "title": "375 KHK Sözleşmeli Bilişim Personeli Alım Şartları, KPSS+YDS ve Sınav Rehberi",
        "category": "ATAMA_KADRO",
        "category_label": "Bilişim Kariyeri",
        "date": "2026-12-13",
        "date_formatted": "13 Aralık 2026",
        "meta_description": "375 sayılı KHK Ek Madde 6 kapsamında büyük ölçekli kamu sözleşmeli bilişim personeli alım şartları, %70 KPSS + %30 YDS hesaplaması, 2x-4x maaş katsayısı ve sınav süreci.",
        "excerpt": "Yazılım, siber güvenlik, sistem, ağ ve veri tabanı uzmanları için kamudaki en yüksek ücretli sözleşmeli kadro olan 375 KHK bilişim alımlarının tüm detayları.",
        "body_html": """
<p>Kamu kurumlarının dijital dönüşüm, siber güvenlik, yapay zekâ ve büyük veri projelerini yürütmek üzere <strong>375 sayılı Kanun Hükmünde Kararname’nin Ek 6. maddesi</strong> kapsamında istihdam ettiği <strong>Büyük Ölçekli Sözleşmeli Bilişim Personeli</strong> kadroları, bilişim sektörü çalışanlarına kamuda özel sektör seviyesinde ücret ve esnek uzmanlık kariyeri sunmaktadır.</p>

<h2>1. Başvuru İçin Temel Öğrenim ve Tecrübe Şartları</h2>
<p><em>Kamu Kurum ve Kuruluşlarının Büyük Ölçekli Bilgi İşlem Birimlerinde Sözleşmeli Bilişim Personeli İstihdamına İlişkin Esas ve Usuller Hakkında Yönetmelik</em> uyarınca adaylarda şu şartlar aranır:</p>
<ul>
  <li><strong>Lisans Mezuniyeti:</strong> Fakültelerin 4 yıllık Bilgisayar Mühendisliği, Yazılım Mühendisliği, Elektrik-Elektronik Mühendisliği, Elektronik ve Haberleşme Mühendisliği, Endüstri Mühendisliği bölümlerinden mezun olmak (veya 2 katı ücret tavanı sınırlı grup için fen-edebiyat/istatistik/matematik/fizik gibi diğer mühendislik ve temel bilim lisanslarından mezun olmak).</li>
  <li><strong>Mesleki Tecrübe:</strong> Ücret tavanının <strong>2 katına kadar</strong> olan pozisyonlar için en az <strong>3 yıl</strong>, <strong>3 veya 4 katına kadar</strong> olan kıdemli/takım lideri pozisyonlar için en az <strong>5 yıl</strong> fiili yazılım geliştirme, sistem/ağ yönetimi veya siber güvenlik tecrübesine sahip olmak (SGK hizmet dökümü ve çalışma belgesiyle belgelendirilir).</li>
  <li><strong>Programlama Dili Bilgisi:</strong> Güncel programlama dillerinden en az ikisini bildiğini üniversite transkripti veya onaylı sertifikalarla belgelemek.</li>
</ul>

<h2>2. KPSS ve YDS Puanı Olmadan Başvurulabilir mi? (%70 + %30 Formülü)</h2>
<p>Yönetmeliğin en önemli avantajı KPSS ve YDS puanı bulunmayan özel sektör mühendislerine de kapıyı açık tutmasıdır. Değerlendirmede <strong>KPSS P3 puanının %70’i</strong> ile <strong>YDS (veya YÖK eşdeğeri TOEFL/PTE) puanının %30’u</strong> toplanır:</p>
<ul>
  <li>Geçerli KPSS P3 puanı olmayan veya belgesini ibraz etmeyen adayın KPSS puanı otomatik olarak <strong>70 (yetmiş)</strong> kabul edilir.</li>
  <li>Geçerli YDS/eşdeğer yabancı dil belgesi olmayan veya ibraz etmeyen adayın yabancı dil puanı ise <strong>0 (sıfır)</strong> kabul edilir.</li>
</ul>
<table>
  <thead>
    <tr>
      <th>Aday Senaryosu</th>
      <th>KPSS P3 (%70)</th>
      <th>YDS / Eşdeğer (%30)</th>
      <th>Ön Değerlendirme Puanı</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>KPSS Yok + YDS Yok</td>
      <td>70 × 0,70 = 49,00</td>
      <td>0 × 0,30 = 0,00</td>
      <td><strong>49,00 Puan</strong> (Sıralamaya girer ama YDS’li rakipler öne geçer)</td>
    </tr>
    <tr>
      <td>KPSS Yok + YDS 80</td>
      <td>70 × 0,70 = 49,00</td>
      <td>80 × 0,30 = 24,00</td>
      <td><strong>73,00 Puan</strong> (Yüksek sınav daveti şansı)</td>
    </tr>
    <tr>
      <td>KPSS 85 + YDS 70</td>
      <td>85 × 0,70 = 59,50</td>
      <td>70 × 0,30 = 21,00</td>
      <td><strong>80,50 Puan</strong> (Çok güçlü sıralama avantajı)</td>
    </tr>
  </tbody>
</table>

<h2>3. Sınav Daveti (10 Katı Aday), Uygulamalı Sınav ve Ücret Katsayıları</h2>
<p>Ön değerlendirme puanına göre en yüksekten başlanarak her pozisyonun <strong>10 katı aday</strong> yazılı ve/veya uygulamalı/sözlü sınava çağrılır. Sınavda canlı kodlama, mimari tasarım, siber güvenlik vaka çözümü, ağ topolojisi veya veritabanı optimizasyonu gibi doğrudan teknik yetkinlik soruları sorulur; başarı için en az <strong>70 puan</strong> almak gerekir.</p>
<p>Sözleşmeli bilişim personeli ücretleri, 657 4/B sözleşmeli personel tavan ücretinin pozisyon grubuna göre <strong>2 katı, 3 katı veya 4 katına</strong> kadar belirlenir ve 4/B’deki 1 yıl istifa yasağına tabi değildir.</p>

<h2>4. Tecrübe Hesabında Kritik Detaylar (3 Yıl / 5 Yıl Nasıl Sayılır?)</h2>
<p>Adayların en çok elendiği aşama mesleki tecrübe hesabıdır. Yönetmeliğe göre staj süreleri, zorunlu askerlik veya bilişim dışı pozisyonlarda geçen hizmetler 3 veya 5 yıllık tecrübe hesabına dahil edilmez. Tecrübenin mutlaka lisans mezuniyeti <strong>sonrasında</strong>, bilişim personeli/yazılım mühendisi/sistem uzmanı unvanlı meslek kodlarıyla (SGK İşyeri Unvan Listesi + ıslak imzalı/kaşeli çalışma belgesi) belgelenmesi şarttır. Güncel ilanlar için <a href="/">ana sayfamızdaki Bilişim Personeli filtresini</a> ve evrak detayları için <a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet Belge Rehberi</a>’ni takip edebilirsiniz.</p>

<h2>5. Uygulamalı Sınavda Başarı Getiren Alan Konuları</h2>
<ul>
  <li><strong>Yazılım Geliştirme:</strong> C#/.NET Core, Java Spring Boot, Python, mikroservis mimarisi, REST API güvenliği, SOLID prensipleri ve SQL performans ayarlama.</li>
  <li><strong>Sistem &amp; Ağ Uzmanlığı:</strong> Linux/Windows Server yönetimi, Active Directory, Docker/Kubernetes, BGP/OSPF, firewall ve yedeklilik mimarileri.</li>
  <li><strong>Siber Güvenlik:</strong> OWASP Top 10, sızma testi (pentest), SIEM/SOC log analizi, ISO 27001 ve 5651/KVKK teknik tedbirleri.</li>
</ul>

<h2>6. Başvuru Öncesi Sertifika ve Sözleşme Yenileme Bilgisi</h2>
<p>375 sayılı KHK sözleşmeli bilişim personeli sözleşmeleri her mali yıl sonunda yenilenir ve başarılı performans gösteren personelin sözleşmesi kurum ihtiyacı devam ettiği sürece uzatılır. Adayların başvuru öncesi güncel YDS/e-YDS veya YÖK eşdeğerlik belgelerinin 5 yıllık geçerlilik süresinin dolmamış olmasına dikkat etmesi gerekir; e-YDS sınavlarının her ay yapılıyor olması eksik puanı olan mühendisler için hızlı çözüm sunar. Sınav duyurusu yapıldığında başvurular çoğunlukla 15 gün içinde Kariyer Kapısı üzerinden alındığı için SGK İşyeri Unvan Listesi, diploma, YDS ve sertifikalar önceden PDF haline getirilmelidir.</p>
""",
        "faqs": [
            ("KPSS’ye hiç girmeden 375 KHK bilişim kadrosuna atanabilir miyim?", "Evet. KPSS puanı olmayanların puanı otomatik 70 sayılır; YDS puanınız ve teknik sınav performansınız yüksekse 10 katı sıralamasına girip atanabilirsiniz."),
            ("Özel sektördeki 3 yıllık yazılım geliştirici tecrübem kabul edilir mi?", "Evet. Kamu veya özel sektörde yazılımcı/sistem/ağ/güvenlik uzmanı olarak çalışılan SGK primli günler toplamı (stajlar hariç) kabul edilir."),
            ("375 KHK bilişim personeli 3+1 kapsamında 4/A memur kadrosuna geçer mi?", "Hayır. 375 KHK Ek 6 sözleşmesi yıllık yenilenen yüksek ücretli uzmanlık sözleşmesidir; 7433 sayılı Kanun’daki 4/B memur kadrosuna geçiş kapsamı dışındadır."),
            ("Bilişim sertifikaları (CEH, AWS, CCNA, PMP) şart mıdır?", "Kıdemli (3x–4x tavan ücretli) siber güvenlik, bulut veya proje yönetimi pozisyonlarında genellikle uluslararası geçerli en az 1–2 teknik sertifika ön koşul olarak istenir."),
        ],
    },
    {
        "slug": "ekpss-basvuru-kura-ve-engelli-memur-atama-rehberi",
        "title": "EKPSS Başvuru, Kura ve Engelli Kamu Personeli Atama Rehberi (2026)",
        "category": "SINAV_KPSS",
        "category_label": "EKPSS Rehberi",
        "date": "2026-12-14",
        "date_formatted": "14 Aralık 2026",
        "meta_description": "EKPSS (Engelli Kamu Personeli Seçme Sınavı) şartları, %40 engelli raporu, ilköğretim kura başvurusu, puan geçerliliği ve ÖSYM EKPSS tercih stratejisi.",
        "excerpt": "657 DMK Madde 53 kapsamındaki engelli memur kontenjanları için EKPSS sınavı ve kura başvuru koşulları, engel grubu düzenlemeleri ve yerleştirme takvimi.",
        "body_html": """
<p>657 sayılı Devlet Memurları Kanunu’nun 53. maddesi uyarınca kamu kurum ve kuruluşları, toplam dolu memur kadrolarının en az <strong>%3’ü oranında</strong> engelli personel çalıştırmakla yükümlüdür. Bu kontenjanların doldurulması için ÖSYM ve Aile ve Sosyal Hizmetler Bakanlığı işbirliğiyle iki yılda bir <strong>Engelli Kamu Personeli Seçme Sınavı (EKPSS)</strong> ve <strong>EKPSS Kura</strong> yerleştirmeleri düzenlenir.</p>

<h2>1. EKPSS ve Kura Başvuru Şartları</h2>
<ul>
  <li><strong>Sağlık Kurulu Raporu Şartı:</strong> Yetkili sağlık kurumlarından alınmış, özür/engel oranı <strong>en az %40 ve üzerinde</strong> olan Erişkinler İçin Engellilik Sağlık Kurulu Raporu’na (veya ÇÖZGER’e) sahip olmak.</li>
  <li><strong>Öğrenim Düzeyine Göre Ayrım:</strong>
    <ul>
      <li><strong>İlkokul / Ortaokul / Özel Eğitim Mezunları:</strong> Merkezi yazılı sınava girmez; doğrudan <strong>EKPSS Kura</strong> usulüyle noter çekilişine katılırlar.</li>
      <li><strong>Ortaöğretim (Lise), Ön Lisans ve Lisans Mezunları:</strong> Öğrenim düzeylerine ve engel gruplarına (Genel, Görme, İşitme, Zihinsel) uygun hazırlanmış EKPSS oturumuna girerler.</li>
    </ul>
  </li>
  <li><strong>Puan Geçerliliği:</strong> EKPSS sınav sonuçları ve kura kayıtları yapıldığı tarihten itibaren <strong>4 yıl süreyle</strong> (iki sınav dönemi boyunca) geçerlidir.</li>
</ul>

<h2>2. EKPSS Sınav Yapısı ve Engel Grubuna Özel Haklar</h2>
<table>
  <thead>
    <tr>
      <th>Test Bölümü</th>
      <th>Soru Sayısı</th>
      <th>Standart Süre</th>
      <th>Ek Süre ve Destek Hakları</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Genel Yetenek (Türkçe + Mat.)</strong></td>
      <td>30 Soru</td>
      <td rowspan="2" style="vertical-align:middle;">60 Dakika (Toplam 60 Soru)</td>
      <td rowspan="2" style="vertical-align:middle;">Okuyucu/İşaretleyici yardımı, büyük puntolu kitapçık ve engel grubuna göre +20 / +40 dakika ek süre verilir.</td>
    </tr>
    <tr>
      <td><strong>Genel Kültür (Tarih, Coğ., Vat., Güncel)</strong></td>
      <td>30 Soru</td>
    </tr>
  </tbody>
</table>

<h2>3. Tercih Süreci, Taban Puanlar ve Evrak Kontrolü</h2>
<p>EKPSS yerleştirme kılavuzunda da tıpkı standart KPSS merkezi atamada olduğu gibi adaylara <strong>30 tercih hakkı</strong> verilir ve 4 haneli <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Nitelik Kodları</a> geçerlidir. Genellikle ilköğretim kura kadrolarında tamamen şans eseri noter çekilişi yapılırken; lise, ön lisans ve lisans EKPSS tercihlerinde puanlar standart KPSS’ye kıyasla 10–15 puan daha düşük seviyelerde (örneğin 68–82 bandında) kapanabilmektedir.</p>
<p>Yerleşme sonrası kurumlar atama aşamasında mevcut engelli sağlık kurulu raporunun yanında atandığı unvandaki görevi yapabileceğine dair çalışma gücü değerlendirmesi ve <a href="/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/">7315 sayılı Kanun kapsamında arşiv araştırması</a> talep eder. Kılavuzda yer alan “Hizmetli” veya “Memur” kadrolarının engel grubunuzla fiilen uyumlu olmasına tercih aşamasında dikkat etmek ileride komisyon iadesi yaşamanızı önler.</p>

<h2>4. İlk Başvuruda Aile ve Sosyal Hizmetler İl Müdürlüğü Adımı</h2>
<p>EKPSS’ye veya Kuraya <em>ilk kez</em> başvuracak adayların ÖSYM Başvuru Merkezine gitmeden önce mutlaka ikamet ettikleri ildeki <strong>Aile ve Sosyal Hizmetler İl Müdürlüğü</strong>’nden <em>“Ön Kabul ve Taahhüt Beyanı Belgesi”</em> düzenletmeleri zorunludur; engel durumunda ve öğrenim düzeyinde değişiklik olmayan eski adaylar sonraki dönemlerde doğrudan ÖSYM AİS üzerinden başvurularını yenileyebilirler.</p>

<h2>5. Engelli Memurların Tayin, İzin ve Nöbet Muafiyeti Hakları</h2>
<ul>
  <li><strong>Bir Defaya Mahsus Yer Değişikliği Hakkı:</strong> Engelli memurlar aday memurluk kısıtına takılmadan, sağlık/engel durumuna bağlı olarak bir defaya mahsus istediği ile veya birime tayin talebinde bulunabilir.</li>
  <li><strong>Gece Nöbeti ve Fazla Mesai Muafiyeti:</strong> 657 DMK md. 101 uyarınca engelli memurlara kendi isteği dışında gece nöbeti ve gece vardiyası görevi verilemez.</li>
  <li><strong>Engelli Öğretmen Atamaları:</strong> Eğitim fakültesi mezunu ve formasyon sahibi engelli adaylar, MEB tarafından ayrıca açılan EKPSS Öğretmen Atama dönemlerine de başvurabilirler.</li>
</ul>

<h2>6. Sık Yapılan Hata: Yanlış Öğrenim Düzeyinden Başvuru</h2>
<p>Lise veya üniversite mezuniyet belgeniz sınav başvuru tarihinde kesinleşmiş ise mutlaka en üst mezuniyet düzeyinizden sınava girmeniz gerekir; örneğin ön lisans diplomasını almış bir adayın lise kura veya EKPSS ortaöğretim oturumuna başvurması yerleşme anında atama iptaline yol açar.</p>

<h2>7. EKPSS Tercihlerinde ÖSYM Nitelik Kodları ve Kurum Seçimi</h2>
<p>EKPSS kılavuzunda yer alan kadrolar ağırlıklı olarak Millî Eğitim Bakanlığı, Sağlık Bakanlığı, Tarım ve Orman Bakanlığı, Adalet Bakanlığı ve üniversitelerin taşra teşkilatlarındadır. Lise ve ön lisans düzeyinde “Hizmetli” ile “Memur” kadroları arasında maaş ve iş tanımı bakımından belirgin farklar bulunduğu için, adayların tercih sırasının üst bölümüne mutlaka kendi öğrenim ve engel durumuna uygun “Memur”, “VHKİ” (6225 sertifikası varsa) veya “Bilgisayar İşletmeni” kadrolarını yazması önerilir.</p>
<p>Tercih listesi oluşturulurken yalnızca yaşanılan il merkezine odaklanmak yerine çevre illerdeki düşük rekabetli taşra kontenjanlarını değerlendirmek yerleşme şansını ciddi ölçüde artırır. Adayların yerleştirme öncesinde sağlık raporlarındaki istihdam ve çalışabileceği alan bilgilerini kontrol ettirmesi, atama aşamasında yaşanabilecek evrak iadelerinin önüne geçer. Atama kararı tebliğ edildikten sonra aday memurluk sürecinde engellilik durumuna uygun erişilebilir çalışma ortamı sağlanması yasal haktır. Güncel EKPSS ve kamu ilanlarını <a href="/">ana sayfamızdan</a> düzenli olarak takip edebilirsiniz.</p>
""",
        "faqs": [
            ("EKPSS puanı kaç yıl geçerlidir?", "EKPSS sonuçları sınavın yapıldığı tarihten itibaren 4 yıl boyunca geçerlidir; aday bu süre içinde açılan tüm EKPSS tercih dönemlerinde puanını kullanabilir."),
            ("Süreli engelli raporu olanlar EKPSS’ye başvurabilir mi?", "Evet. Başvuru tarihinde geçerlilik süresi devam eden en az %40 oranlı raporla sınava girilebilir; atama aşamasında raporun güncel veya yenilenmiş olması istenir."),
            ("Hem normal KPSS’ye hem EKPSS’ye aynı yıl girebilir miyim?", "Evet. Şartları taşıyan engelli adaylar hem EKPSS oturumuna hem de standart KPSS oturumlarına ayrı ayrı başvurup iki ayrı kanalda şansını deneyebilir."),
            ("EKPSS ile atanan memurun tayin hakkı farklı mıdır?", "Evet, engelli memurlar 657 DMK m.72 ve ilgili yönetmelik uyarınca engel durumuna bağlı yer değişikliği (tayin) hakkından aday memurluk kısıtlarına takılmadan bir defaya mahsus öncelikli yararlanabilir."),
        ],
    },
]
