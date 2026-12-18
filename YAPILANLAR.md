# Yapılanlar – 5. Sınıf BTY Yerel Ağ (LAN) Etkinlik Portalı

**Tarih:** 16 Aralık 2026  
**Proje Klasörü:** `/home/pardus/Belgeler/Ogretmenlik/bty_portal`  
**Kaynak Kitap:** `BİLİŞİM TEKNOLOJİLERİ VE YAZILIM - 5. Sınıf.pdf` (191 sayfa, 6 Tema)

---

## 1. Belirlenen Pedagojik ve Teknik Kararlar
- **Sınıf Düzeni:** 18 bilgisayar – 36 öğrenci (her bilgisayarda 2 öğrenci, ortak gönderim).
- **Rol Modeli:** **Sürücü** (klavye/fare kullanır) ve **Kılavuz** (PDF kitabı okur, kontrol eder); etkinlik bitiminde tek tıkla rol değişimi önerisi.
- **Kitap Erişimi:** Ders kitabı PDF olarak tüm öğrenci bilgisayarlarında yerel duruyor; portal her etkinlikte ilgili sayfa numarasını (`📖 Sayfa X`) göstererek yönlendiriyor.
- **Ağ Yapısı:** İnternet ve harici kütüphane gerektirmeyen yerel ağ (LAN) sunucusu (Python 3 standart kütüphanesi + SQLite).
- **Değerlendirme Kuralı:** Tam otomatik değerlendirme + **2 düzeltme hakkı** (toplam 3 deneme). İlk 2 denemede hatalı maddelerde ipucu verilir; tam puan alındığında veya 3. denemede kesin sonuç ve doğru cevaplar gösterilir.

---

## 2. Oluşturulan Dosyalar
- `server.py` – Çok iş parçacıklı (ThreadingHTTPServer) yerel sunucu, SQLite (`portal.db`) veritabanı, otomatik puanlama motoru, dosya yükleme (`uploads/`), öğretmen erişim kodu doğrulaması ve Excel uyumlu (UTF-8 BOM) CSV dışa aktarım.
- `curriculum.json` – Kitaptaki **tüm 6 tema ve 95 etkinliğin** (Performans Görevleri ve Tema Sonu Değerlendirmeleri dâhil) tam otomatik cevap anahtarlı içerikleri.
- `static/index.html` – Öğrenci ortak oturum ekranı, 6 tema sekmesi, rol değiştirme, 6 farklı interaktif etkinlik arayüzü ve anında geri bildirim.
- `static/teacher.html` – `/ogretmen` paneli: Canlı 18 Bilgisayar Panosu (5 sn yenileme), 6 Tema & Etkinlik Aç/Kapat kontrolü, zorlanılan etkinlik analizi, dosya indirme, CSV dışa aktarım ve sınıf yönetimi.
- `static/style.css` – Çevrimdışı çalışan, 5. sınıf dostu arayüz stilleri.
- `baslat.sh` & `README.md` – Tek komutla başlatma betiği ve kullanım kılavuzu.

---

## 3. Hazırlanan Müfredat Kapsamı (95 / 95 Hazır)
Tüm 95 etkinlik `server.py` değerlendirme motoruyla hem hatalı 1. deneme hem de 100 puanlık doğru deneme senaryolarında otomatik test edilip doğrulandı:

| Etkinlik Türü | Adet | Açıklama |
| :--- | :---: | :--- |
| `matching` | 37 | Eşleştirme / Sınıflandırma |
| `file_checklist` | 19 | Dijital Ürün Dosya Teslimi + Öz-Değerlendirme Kontrol Listesi |
| `mcq` | 18 | Çoktan Seçmeli *(6 Tema Sonu Değerlendirmesi dâhil)* |
| `true_false` | 9 | Doğru / Yanlış |
| `keywords` | 7 | Anahtar Kavram + Kelime Sayısı Kontrollü Açık Uçlu |
| `ordering` | 5 | Algoritma / İşlem Adımı Sıralama |
| **Toplam** | **95** | **0 iskelet, 95 tam otomatik hazır etkinlik** |

---

## 4. Hızlı Başlatma
```bash
cd /home/pardus/Belgeler/Ogretmenlik/bty_portal
./baslat.sh
```
- Öğrenci ekranı: Terminalde yazan `http://<LAN-IP>:8000`
- Öğretmen ekranı: `http://localhost:8000/ogretmen` (terminaldeki 6 haneli erişim kodu ile)
