# 5. Sınıf BTY – Yerel Ağ (LAN) Etkinlik ve Değerlendirme Portalı

18 bilgisayar – 36 öğrenci (her bilgisayarda 2 öğrenci: **Sürücü** ve **Kılavuz**) laboratuvar düzeni için tasarlanmış, internet ve harici paket kurulumu gerektirmeyen yerel ağ (LAN) etkinlik ve sınıf takip portalı.

---

## Temel Özellikler

### Öğrenci Tarafı (`/`)
- **Sıfır Bağımlılık:** Yalnızca Python 3 standart kütüphanesi ve SQLite (`portal.db`) ile Pardus, Linux ve Windows üzerinde anında çalışır.
- **95 Tam Otomatik Etkinlik (6 Tema):** 5. Sınıf BTY ders kitabındaki 6 temanın **95 etkinliğinin tamamı** (Performans Görevleri ve Tema Sonu Değerlendirmeleri dâhil) sayfa numaraları ve cevap anahtarlarıyla hazırdır.
- **Ortak Oturum & Rol Değişimi:** Her bilgisayarda iki öğrenci (**⌨️ Sürücü** ve **📖 Kılavuz**) birlikte giriş yapar; etkinlik bitiminde tek tıkla rol değiştirme önerisi sunulur.
- **IP Tabanlı Otomatik PC Tanıma & Sınıf Kilidi:** Sabit IP tanımlı laboratuvar bilgisayarları otomatik tanınır ve kilitlenir; öğretmen o dersin sınıfını kilitleyerek yanlış sınıf seçimini önler.
- **Kesintisiz Giriş & Tek Tıkla Devam:** Tarayıcı yanlışlıkla kapatılıp açıldığında aynı bilgisayar için **"▶️ Tek Tıkla Devam Et"** seçeneği çıkar; etkinlik ilerlemesi ve deneme hakları bilgisayar bazında korunur.
- **Otomatik Değerlendirme + 2 Düzeltme Hakkı:** İlk gönderim + 2 düzeltme (toplam 3 deneme). İlk iki denemede hatalı maddelerde ipucu verilir; tam puan alındığında veya 3. denemede kesin sonuç ve doğru cevaplar gösterilir.

### Öğretmen Yönetim Paneli (`/ogretmen`)
- **🖥️ Canlı Laboratuvar:** 18 bilgisayarın 5 saniyede bir güncellenen anlık bağlantı durumu, her kartta o ders aktif olan etkinliklerin mini durum etiketleri (`✓`, `…`, `!`), aktif ders sınıfı kilidi ve tek tıkla oturum temizleme.
- **📈 Bilgisayar Bazlı İlerleme Matrisi & Geçmiş Haftalar:**
  - **Aktif Etkinlikler**, **Haftaya Göre** (tarihlerden otomatik haftalık gruplama), **Temaya Göre** (kapalı etkinlikler dâhil) ve **Dönem Özeti** görünümleri.
  - Renkli puan hücrelerine tıklayarak **Detaylı Cevap İnceleme** (öğrencinin her soruya verdiği yanıt, doğru cevap, yüklenen dosya) ve **🔄 Deneme Hakkını Sıfırlama**.
  - Bilgisayar adına veya canlı PC kartına tıklayarak **Bilgisayar İlerleme Karnesi** (geçmiş haftaların kronolojik dökümü ve eksik/yapılmayan etkinlikler).
  - Dönem özetini tek tıkla Excel uyumlu (UTF-8 BOM) CSV olarak dışa aktarma.
- **📚 6 Tema & Etkinlik Kontrolü + Önizle / Düzenle:**
  - Ders başında işlenecek etkinlikleri tek tek veya tema bazlı açma/kapatma.
  - **👁️ Önizle & Test Et (Sandbox):** Kapalı etkinlikler dâhil her etkinliği veritabanına kayıt yazmadan ve deneme sınırı olmadan öğrenci gözüyle test etme; tek anahtarla **🔑 Cevap Anahtarı ve İpuçlarını** satır içi görüntüleme.
  - **✏️ Panelden Doğrudan Düzenleme:** `curriculum.json` dosyasını elle açmadan başlık, yönerge, soru, şık, doğru cevap, ipucu ve anahtar kelimeleri tarayıcıdan düzenleyip (otomatik yedek alarak) kaydetme.
- **📊 Sonuçlar & CSV:** Etkinlik filtresi, PC/öğrenci arama, *"Sadece son denemeyi göster"* seçeneği, seçili etkinliği henüz yapmayan bilgisayarlar listesi, dosya indirme ve Excel uyumlu CSV dışa aktarım.
- **💻 Bilgisayarlar (IP) & 🏫 Sınıflar:** Laboratuvar bilgisayarlarının kod/etiket/IP eşleştirmelerini ve sınıf listesini panelden yönetme.

---

## Desteklenen Etkinlik Türleri

| Tür | Açıklama |
| :--- | :--- |
| `matching` | Eşleştirme / Sınıflandırma |
| `true_false` | Doğru / Yanlış |
| `mcq` | Çoktan Seçmeli *(Tema Sonu Değerlendirmeleri dâhil)* |
| `ordering` | Algoritma / İşlem Adımı Sıralama |
| `keywords` | Anahtar Kavram + Kelime Sayısı Kontrollü Açık Uçlu |
| `file_checklist` | Dijital Ürün Dosya Teslimi + Öz-Değerlendirme Kontrol Listesi |

---

## Başlatma

### Pardus / Linux
```bash
cd /home/pardus/Belgeler/Ogretmenlik/bty_portal
./baslat.sh
```

### Windows
Klasör içindeki `Baslat.bat` dosyasına çift tıklayın (Python 3 kurulu olmalıdır).

Terminalde görünen **LAN adresini** (`http://<IP>:8000`) öğrenci bilgisayarlarında, **6 haneli erişim kodunu** ise öğretmen bilgisayarında `http://localhost:8000/ogretmen` adresinde kullanınız.

### Render.com Üzerinde Yayınlama (İsteğe Bağlı)
1. [render.com](https://render.com) hesabınızla giriş yapıp **New + → Blueprint** (veya **Web Service**) seçin.
2. GitHub'daki `bty_portal` deponuzu seçin (`render.yaml` ayarları otomatik algılar).
3. **Environment** sekmesinden `TEACHER_PIN` değerini kendi öğretmen şifrenizle değiştirin.
4. Oluşan `https://...onrender.com` adresinden öğrenci ekranına, `/ogretmen` adresinden öğretmen paneline erişebilirsiniz.

---

## Veri Gizliliği
Öğrenci gönderimleri (`portal.db`), yüklenen dosyalar (`uploads/`) ve otomatik yedekler (`backups/`) yalnızca yerel bilgisayarda tutulur; `.gitignore` ile sürüm kontrolü dışında bırakılmıştır.

## Dokümantasyon
- [CHANGELOG.md](CHANGELOG.md) – Sürüm ve tarih bazlı değişiklik günlüğü
- [ROADMAP.md](ROADMAP.md) – Planlanan geliştirmeler ve yol haritası
