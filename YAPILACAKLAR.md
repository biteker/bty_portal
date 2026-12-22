# Yapılacaklar – Sonraki Oturum Planı

Bu dosya bir sonraki oturumda kaldığımız yerden devam etmek için hazırlanmıştır.

---

## 1. Laboratuvar Pilot Testi (İlk Öncelik)
- [ ] Öğretmen bilgisayarında `./baslat.sh` çalıştırıp 2-3 öğrenci bilgisayarından LAN erişimini (`http://<IP>:8000`) test etmek.
- [ ] Güvenlik duvarı (ufw / okul ağı) 8000 portunu engelliyorsa izin kuralını kontrol etmek.
- [ ] 1. Temadaki örnek bir derste (ör. 5. ve 24. Etkinlik) 18 bilgisayar aynı anda bağlıyken canlı panoyu gözlemlemek.

## 2. Pedagojik & Sınıf Yönetimi Geliştirmeleri (İsteğe Bağlı)
- [ ] **Bireysel Çıkış Bileti (Exit Ticket):** Ders sonu son 3 dakikada her öğrencinin (36 öğrenci) tek başına yanıtlayacağı 1-2 soruluk mini bireysel yoklama/pekiştirme ekranı eklemek *(PC bazlı matristen ayrı bir mini rapor olarak)*.
- [ ] **Otomatik Rol Değişimi Zamanlayıcısı:** Öğretmen panelinden ayarlanabilen geri sayım (ör. 15 dk) bitince tüm öğrenci ekranlarında "Sürücü ve Kılavuz yer değiştirsin!" uyarısı göstermek.

## 3. Öğretmen Paneli İyileştirmeleri (Öncelikli Yeni Tasarım)

### 3.1. Etkinlik Önizleme, Test Etme ve Panelden Düzenleme
- [x] **Öğretmen Önizleme ve Test Modu (Sandbox):** `6 Tema & Etkinlik Kontrolü` sekmesinde her etkinliğin yanına (kapalı/pasif etkinlikler dâhil) **"Önizle / Test Et"** butonu eklemek. Öğrenci arayüzüyle birebir test edebilme, gerçek değerlendirme motorunu (`grade_activity`) veritabanına kayıt yazmadan ve deneme hakkı sınırı olmadan çalıştırma ("Sıfırla / Tekrar Dene").
- [x] **Cevap Anahtarı ve İpuçları Görünümü:** Önizleme ekranında tek anahtarla doğru cevapları, ipuçlarını, açık uçlu (`keywords`) anahtar kelimelerini ve minimum kelime sayılarını satır içi görüntülemek.
- [x] **Panelden Etkinlik Düzenleme ve Kaydetme:** `curriculum.json` dosyasını elle açmadan önizleme/düzenleme ekranından yönerge, soru metni, şıklar, doğru cevap, ipucu ve anahtar kelimeleri düzenleyip (otomatik yedek alarak) doğrudan kaydetmek.

### 3.2. Bilgisayar Bazlı İlerleme Matrisi ve Geçmiş Haftalar Takibi
> **Tasarım Kararı:** Öğrenci giriş ekranında **serbest isim yazımı** korunacak; takip şimdilik **bilgisayar numarasına (`PC-01`..`PC-18`)** göre yapılacak (ilgili masanın Sürücü/Kılavuz isimleri eşlik edecek).

- [x] **Esnek Öğrenci Girişi & Oturuma Devam Et (Seçenek 1):** IP kilidi aktifken aynı PC'den yeniden girişte "başka oturum var" engelini kaldırmak; tarayıcı kapanıp açıldığında *"Önceki Oturuma Devam Et"* tek tık butonu göstermek; etkinlik ilerlemesi ve deneme hakkını `(sınıf, pc_no)` bazlı tutmak.
- [x] **Sınıf İlerleme Matrisi (PC × Etkinlik):** Satırlarda bilgisayarlar, sütunlarda etkinlikler olacak şekilde renkli durum tablosu (`🟢 Tamamlandı / Puan`, `🟡 Devam / Eksik`, `🔴 Hak Bitti`, `⚪ Yapılmadı`).
- [x] **Geçmiş Haftalar ve Kapsam Filtreleri:** Haftada 4–5 etkinlik biriktiğinde tablonun şişmemesi için kapsam seçici eklemek:
  - `Aktif Etkinlikler` (o dersin etkinlikleri)
  - `Haftaya / Tarihe Göre` (gönderim tarihlerinden otomatik haftalık gruplama)
  - `Temaya Göre` (1–6. Tema — kapalı etkinlikler dâhil)
  - `Dönem Özeti` (tema bazlı tamamlanma oranı ve ortalama puan özeti + Excel/CSV dışa aktarma)
- [x] **Bilgisayar / Masa İlerleme Karnesi:** Matriste bir bilgisayara tıklayınca geçmiş haftalardaki tüm çalışmalarını kronolojik olarak (tarih, etkinlik, Sürücü/Kılavuz, deneme sayısı, puan) ve eksik/yapılmayan etkinlikleri görmek.
- [x] **Canlı Laboratuvar Kartlarında Anlık Etkinlik İkonları:** Her PC kartında o ders aktif olan etkinliklerin mini durum etiketlerini göstermek ve karta tıklayınca masa detayına gitmek.
- [x] **Detaylı Cevap İnceleme & Deneme Hakkı Sıfırlama:** Matriste bir hücreye veya sonuç satırına tıklayınca öğrencilerin verdiği gerçek cevapları (özellikle `keywords` açık uçlu yanıtlarını), yüklenen dosyayı görüntülemek ve aynı pencereden deneme hakkını sıfırlayabilmek.
- [x] **Sonuçlar Sekmesi Akıllı Filtreleri:** Etkinlik filtresi, arama, "Sadece son denemeyi göster" seçeneği ve seçili etkinliği henüz yapmayan bilgisayarları listeleme.

### 3.3. Diğer Panel İyileştirmeleri
- [ ] **Sabit Öğretmen Şifresi Seçeneği:** Her açılışta rastgele 6 haneli kod yerine isteğe bağlı kalıcı şifre/PIN belirleme.
- [ ] **Veritabanı Yedekleme ve Dönem Sonu Arşivleme:** Tek tıkla `portal.db` yedeği indirme ve yeni dönem başında eski verileri arşivleyip temiz başlama *(aktif oturum temizleme zaten mevcut)*.

## 4. İçerik Gözden Geçirme
- [ ] 3.1'deki önizleme/düzenleme ekranını kullanarak tüm etkinlikleri gözden geçirmek; derste öğrencilerin zorlandığı veya ifadesi sadeleştirilebilecek soruları, ipuçlarını ve anahtar kelimeleri panelden ince ayarlamak.

## 5. Başka Öğretmenlerin ve Okulların Kullanımına Uygun Yeni Özellikler
- [ ] **İlk Kurulum Sihirbazı (Setup Wizard):** Başka bir öğretmen uygulamayı ilk kez açtığında kendi okul/öğretmen adını, sınıf listesini ve laboratuvar bilgisayar sayısını tarayıcıdan 1 dakikada tanımlayabilmesi.
- [ ] **Otomatik Ağ / Bilgisayar Tarama (LAN Keşfi):** Öğretmen panelinde "Ağdaki Bilgisayarları Tara" butonu ile farklı okullardaki laboratuvar bilgisayarlarının IP ve host adlarını otomatik bulup tek tıkla `Bilgisayarlar (IP)` listesine aktarma.
- [ ] **Çoklu Öğretmen & Ders / Sınıf Düzeyi Desteği:** Aynı okulda veya farklı okullarda birden fazla öğretmenin (ve 6. sınıf BTY ya da farklı derslerin) kendi `curriculum.json` paketlerini seçip kullanabilmesi, etkinlik paketlerini dışa/içe aktarabilmesi (JSON paylaşımı).
- [ ] **Kolay Paketleme & Tek Tıkla Başlatıcı:** Pardus/Linux (`.desktop` kısayolu) ve Windows (`Baslat.bat`) için teknik bilgi gerektirmeyen tek tıkla başlatma ve otomatik güncelleme/yedekleme aracı.
- [ ] **Panelden Yeni Etkinlik & Soru Oluşturucu:** 3.1'deki düzenleme formu altyapısını genişleterek diğer öğretmenlerin kod/JSON açmadan tarayıcı üzerinden yeni eşleştirme, D/Y, çoktan seçmeli veya dosya teslimi etkinliği ekleyebilmesi.
