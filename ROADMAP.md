# Yol Haritası (Roadmap)

Bu dosya, 5. Sınıf BTY Portalı için planlanan gelecek geliştirme ve iyileştirmeleri içerir. Tamamlanan özellikler [CHANGELOG.md](CHANGELOG.md) dosyasına taşınır.

---

## 1. Laboratuvar Pilot Testi & İçerik Gözden Geçirme
- [ ] Öğretmen bilgisayarında `./baslat.sh` çalıştırıp 18 bilgisayar aynı anda bağlıyken canlı panoyu ve yeni ilerleme matrisini ders içinde gözlemlemek.
- [ ] Paneldeki **Önizle / Düzenle** ekranını kullanarak 6 temadaki etkinlikleri gözden geçirmek; öğrencilerin zorlandığı soru, ipucu ve anahtar kelimeleri ince ayarlamak.

## 2. Öğretmen Paneli & Yönetim İyileştirmeleri
- [ ] **Sabit Öğretmen Şifresi Seçeneği:** Her açılışta rastgele 6 haneli kod yerine isteğe bağlı kalıcı şifre/PIN belirleme.
- [ ] **Veritabanı Yedekleme ve Dönem Sonu Arşivleme:** Tek tıkla `portal.db` yedeği indirme ve yeni dönem başında eski verileri arşivleyip temiz başlama *(aktif oturum temizleme zaten mevcut)*.

## 3. Pedagojik & Sınıf Yönetimi Geliştirmeleri
- [ ] **Bireysel Çıkış Bileti (Exit Ticket):** Ders sonu son 3 dakikada her öğrencinin (36 öğrenci) tek başına yanıtlayacağı 1–2 soruluk mini bireysel yoklama/pekiştirme ekranı *(PC bazlı matristen ayrı bir mini rapor olarak)*.
- [ ] **Otomatik Rol Değişimi Zamanlayıcısı:** Öğretmen panelinden ayarlanabilen geri sayım (ör. 15 dk) bitince tüm öğrenci ekranlarında *"Sürücü ve Kılavuz yer değiştirsin!"* uyarısı göstermek.

## 4. Başka Öğretmenlerin ve Okulların Kullanımına Uygun Özellikler
- [ ] **İlk Kurulum Sihirbazı (Setup Wizard):** Başka bir öğretmen uygulamayı ilk kez açtığında okul/öğretmen adını, sınıf listesini ve laboratuvar bilgisayar sayısını tarayıcıdan 1 dakikada tanımlayabilmesi.
- [ ] **Otomatik Ağ / Bilgisayar Tarama (LAN Keşfi):** Öğretmen panelinde *"Ağdaki Bilgisayarları Tara"* butonu ile farklı okullardaki laboratuvar bilgisayarlarının IP ve host adlarını otomatik bulup `Bilgisayarlar (IP)` listesine aktarma.
- [ ] **Çoklu Öğretmen & Ders / Sınıf Düzeyi Desteği:** Birden fazla öğretmenin (ve 6. sınıf BTY ya da farklı derslerin) kendi `curriculum.json` paketlerini seçip kullanabilmesi, etkinlik paketlerini dışa/içe aktarabilmesi.
- [ ] **Kolay Paketleme & Tek Tıkla Başlatıcı:** Pardus/Linux (`.desktop` kısayolu) ve Windows (`Baslat.bat`) için teknik bilgi gerektirmeyen tek tıkla başlatma ve otomatik yedekleme aracı.
- [ ] **Panelden Yeni Etkinlik & Soru Oluşturucu:** Mevcut düzenleme formu altyapısını genişleterek tarayıcı üzerinden yeni eşleştirme, D/Y, çoktan seçmeli veya dosya teslimi etkinliği ekleyebilme.
