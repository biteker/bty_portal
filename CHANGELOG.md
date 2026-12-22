# Değişiklik Günlüğü (Changelog)

Bu projedeki tüm önemli değişiklikler [Keep a Changelog](https://keepachangelog.com/tr/1.0.0/) standardına göre burada belgelenir.

---

## [1.1.0] - 2026-12-22

### Eklendi
- **Öğretmen Önizleme ve Test Modu (Sandbox):** `6 Tema & Etkinlik Kontrolü` sekmesinde kapalı etkinlikler dâhil tüm etkinlikleri veritabanına kayıt yazmadan ve deneme hakkı sınırı olmadan test edebilme.
- **Cevap Anahtarı ve İpuçları Görünümü:** Önizleme ekranında tek anahtarla doğru cevapları, ipuçlarını, açık uçlu (`keywords`) anahtar kelimelerini ve minimum kelime sayılarını satır içi görüntüleme.
- **Panelden Etkinlik Düzenleme ve Kaydetme:** `curriculum.json` dosyasını elle açmadan başlık, sayfa, yönerge, soru, şık, doğru cevap, ipucu ve anahtar kelimeleri tarayıcıdan düzenleyip (`backups/` klasörüne otomatik yedek alarak) kaydetme.
- **Bilgisayar Bazlı İlerleme Matrisi (`📈 İlerleme Matrisi`):** `Aktif Etkinlikler`, `Haftaya Göre` (otomatik tarih gruplama), `Temaya Göre` (kapalı etkinlikler dâhil) ve `Dönem Özeti` görünümleri + Excel uyumlu Dönem Özeti CSV dışa aktarımı.
- **Bilgisayar İlerleme Karnesi:** PC adına veya canlı PC kartına tıklayınca geçmiş haftalardaki tüm çalışmaların kronolojik dökümünü ve eksik/yapılmayan etkinlikleri görüntüleme.
- **Detaylı Cevap İnceleme & Deneme Hakkı Sıfırlama:** Matris hücresine veya sonuç satırına tıklayınca öğrencilerin her denemedeki gerçek cevaplarını, doğru cevapları ve yüklenen dosyayı inceleme; tek tıkla deneme hakkını sıfırlama.
- **Canlı Laboratuvar Mini Etkinlik Etiketleri:** Her PC kartında o ders aktif olan etkinliklerin anlık durum etiketleri (`✓`, `…`, `!`).
- **Sonuçlar Sekmesi Akıllı Filtreleri:** Etkinlik filtresi, PC/öğrenci arama, *"Sadece son denemeyi göster"* seçeneği ve seçili etkinliği henüz yapmayan bilgisayarlar listesi.
- **Tek Tıkla Oturuma Devam Et:** Öğrenci tarayıcıyı kapatıp açtığında aynı bilgisayar için aktif oturumu tek tıkla sürdürme.

### Değiştirildi
- **Esnek Öğrenci Girişi:** IP eşleşmesi doğrulanan fiziksel bilgisayardan yeniden girişte *"başka oturum var"* engeli kaldırıldı; etkinlik ilerlemesi ve deneme hakları `(sınıf, pc_no)` bazlı tutulmaya başlandı.
- **Dokümantasyon Standardı:** `YAPILANLAR.md` → `CHANGELOG.md`, `YAPILACAKLAR.md` → `ROADMAP.md` olarak GitHub standardına geçirildi; `backups/` klasörü `.gitignore` listesine eklendi.

---

## [1.0.0] - 2026-12-16

### Eklendi
- **Yerel Ağ (LAN) Sunucusu (`server.py`):** Sıfır harici bağımlılıkla (Python 3 + SQLite `portal.db`) 18 bilgisayar / 36 öğrenci için ortak oturum (**Sürücü – Kılavuz**) ve rol değişimi sistemi.
- **Tam Müfredat (`curriculum.json`):** 5. Sınıf BTY ders kitabındaki 6 temanın **95 etkinliğinin tamamı** (37 `matching`, 19 `file_checklist`, 18 `mcq`, 9 `true_false`, 7 `keywords`, 5 `ordering`) otomatik puanlama ve 2 düzeltme hakkı (toplam 3 deneme) desteğiyle hazırlandı.
- **Öğrenci Portalı (`static/index.html`):** Ortak giriş, IP tabanlı otomatik PC tanıma, aktif sınıf kilidi, 6 tema sekmesi ve 6 farklı interaktif etkinlik arayüzü.
- **Öğretmen Paneli (`static/teacher.html`):** Canlı 18 bilgisayar panosu, 6 tema etkinlik aç/kapat kontrolü, zorlanılan etkinlik analizi, dosya indirme, CSV dışa aktarım, bilgisayar (IP) ve sınıf yönetimi.
- **Başlatıcılar & Yayınlama:** Pardus/Linux (`baslat.sh`), Windows (`Baslat.bat`) ve Render.com (`render.yaml`) desteği.
