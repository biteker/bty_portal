# 5. Sınıf BTY – Yerel Ağ (LAN) Etkinlik ve Değerlendirme Portalı

18 bilgisayar – 36 öğrenci (her bilgisayarda 2 öğrenci: **Sürücü** ve **Kılavuz**) düzenine göre tasarlanmış, internet ve ek kurulum gerektirmeyen yerel ağ etkinlik portalı.

## Özellikler
- **Sıfır Bağımlılık:** Yalnızca Python 3 (Pardus / Linux / Windows) ile çalışır; veriler `portal.db` (SQLite) dosyasında saklanır.
- **Tüm 6 Tema İskeleti:** 5. Sınıf BTY kitabındaki 6 temanın **95 etkinliği** sayfa numaralarıyla birlikte hazır. Her temada kitaptan birebir alınmış tam otomatik örnek etkinlikler ve kolayca genişletilebilir iskeletler bulunur.
- **Ortak Oturum & Rol Değişimi:** Her bilgisayarda 2 öğrenci aynı anda giriş yapar, etkinlik bitiminde tek tıkla Sürücü/Kılavuz rollerini değiştirir.
- **Otomatik Değerlendirme + 2 Düzeltme Hakkı:** İlk gönderim + 2 düzeltme (toplam 3 deneme). Hatalı maddelerde ipucu verilir; tam puan alındığında veya 3. denemede doğru cevaplar açılır.
- **Öğretmen Canlı Panosu (`/ogretmen`):** 18 bilgisayarın anlık durumu, etkinlik açma/kapatma, zorlanılan etkinlik analizi, dosya indirme ve Excel uyumlu CSV dışa aktarım.

## Başlatma

### Pardus / Linux
```bash
cd /home/pardus/Belgeler/Ogretmenlik/bty_portal
./baslat.sh
```

### Windows
Klasör içindeki `Baslat.bat` dosyasına çift tıklayın (Python 3 kurulu olmalıdır).

### Render.com Üzerinde Yayınlama
1. [render.com](https://render.com) hesabınızla giriş yapıp **New + → Blueprint** (veya **Web Service**) seçin.
2. GitHub'daki `bty_portal` deponuzu seçin (`render.yaml` ayarları otomatik algılar).
3. **Environment** sekmesinden `TEACHER_PIN` değerini kendi öğretmen şifrenizle değiştirin.
4. Oluşan `https://...onrender.com` adresinden öğrenci ekranına, `/ogretmen` adresinden öğretmen paneline erişebilirsiniz.

Terminalde görünen **LAN adresini** öğrencilere, **6 haneli erişim kodunu** ise `/ogretmen` sayfasında kendiniz için kullanınız.

## Etkinlik Ekleme / Düzenleme
`curriculum.json` dosyasını düzenleyerek iskelet etkinlikleri şu 6 otomatik türden birine kolayca dönüştürebilirsiniz:
- `matching` (Eşleştirme)
- `true_false` (Doğru / Yanlış)
- `mcq` (Çoktan Seçmeli)
- `ordering` (Algoritma / Adım Sıralama)
- `keywords` (Anahtar Kavramlı Açık Uçlu)
- `file_checklist` (Dosya Yükleme + Öz-Değerlendirme Kontrol Listesi)
