# Yapılacaklar – Sonraki Oturum Planı

Bu dosya bir sonraki oturumda kaldığımız yerden devam etmek için hazırlanmıştır.

---

## 1. Laboratuvar Pilot Testi (İlk Öncelik)
- [ ] Öğretmen bilgisayarında `./baslat.sh` çalıştırıp 2-3 öğrenci bilgisayarından LAN erişimini (`http://<IP>:8000`) test etmek.
- [ ] Güvenlik duvarı (ufw / okul ağı) 8000 portunu engelliyorsa izin kuralını kontrol etmek.
- [ ] 1. Temadaki örnek bir derste (ör. 5. ve 24. Etkinlik) 18 bilgisayar aynı anda bağlıyken canlı panoyu gözlemlemek.

## 2. Pedagojik & Sınıf Yönetimi Geliştirmeleri (İsteğe Bağlı)
- [ ] **Bireysel Çıkış Bileti (Exit Ticket):** Ders sonu son 3 dakikada her öğrencinin (36 öğrenci) tek başına yanıtlayacağı 1-2 soruluk mini bireysel yoklama/pekiştirme ekranı eklemek.
- [ ] **Otomatik Rol Değişimi Zamanlayıcısı:** Öğretmen panelinden ayarlanabilen geri sayım (ör. 15 dk) bitince tüm öğrenci ekranlarında "Sürücü ve Kılavuz yer değiştirsin!" uyarısı göstermek.
- [ ] **Deneme Hakkı Sıfırlama:** Öğretmen panelinden belirli bir PC'nin bir etkinlikteki deneme hakkını sıfırlayabilme butonu eklemek.

## 3. Öğretmen Paneli İyileştirmeleri
- [ ] **Detaylı Cevap İnceleme:** Sonuçlar tablosunda bir gönderime tıklayınca öğrencinin hangi soruya ne yanıt verdiğini (özellikle `keywords` açık uçlu yanıtlarını) açılır pencerede görüntülemek.
- [ ] **Sabit Öğretmen Şifresi Seçeneği:** Her açılışta rastgele 6 haneli kod yerine isteğe bağlı kalıcı şifre/PIN belirleme.
- [ ] **Dönem/Ders Sıfırlama & Yedekleme:** Tek tıkla `portal.db` yedeği alma veya yeni sınıf/dönem için oturumları temizleme.
- [ ] **Panelden Etkinlik Düzenleme:** `curriculum.json` dosyasını elle açmadan öğretmen panelinden soru/ipucu düzenleyebilme.

## 4. İçerik Gözden Geçirme
- [ ] Derste uyguladıkça öğrencilerin zorlandığı veya ifadesi sadeleştirilebilecek etkinlik sorularını `curriculum.json` üzerinden ince ayarlamak.

## 5. Başka Öğretmenlerin ve Okulların Kullanımına Uygun Yeni Özellikler
- [ ] **İlk Kurulum Sihirbazı (Setup Wizard):** Başka bir öğretmen uygulamayı ilk kez açtığında kendi okul/öğretmen adını, sınıf listesini ve laboratuvar bilgisayar sayısını tarayıcıdan 1 dakikada tanımlayabilmesi.
- [ ] **Otomatik Ağ / Bilgisayar Tarama (LAN Keşfi):** Öğretmen panelinde "Ağdaki Bilgisayarları Tara" butonu ile farklı okullardaki laboratuvar bilgisayarlarının IP ve host adlarını otomatik bulup tek tıkla `Bilgisayarlar (IP)` listesine aktarma.
- [ ] **Çoklu Öğretmen & Ders / Sınıf Düzeyi Desteği:** Aynı okulda veya farklı okullarda birden fazla öğretmenin (ve 6. sınıf BTY ya da farklı derslerin) kendi `curriculum.json` paketlerini seçip kullanabilmesi, etkinlik paketlerini dışa/içe aktarabilmesi (JSON paylaşımı).
- [ ] **Kolay Paketleme & Tek Tıkla Başlatıcı:** Pardus/Linux (`.desktop` kısayolu) ve Windows (`Baslat.bat`) için teknik bilgi gerektirmeyen tek tıkla başlatma ve otomatik güncelleme/yedekleme aracı.
- [ ] **Panelden Etkinlik & Soru Oluşturucu:** Diğer öğretmenlerin kod/JSON açmadan tarayıcı üzerinden yeni eşleştirme, D/Y, çoktan seçmeli veya dosya teslimi etkinliği ekleyebilmesi.
