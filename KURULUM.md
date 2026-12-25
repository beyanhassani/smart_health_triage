# Kurulum ve Çalıştırma Kılavuzu

Smart AI Health & Triage Assistant – EBLG443 Tasarım Kalıpları dönem projesi.

## 1. Gereksinimler

| Gereksinim | Ayrıntı |
|---|---|
| Python | 3.11 veya üzeri (geliştirme ortamında 3.12 ile denenmiştir) |
| Git | Depoyu klonlamak için |
| Harici kütüphane | **Yok.** Yalnızca Python standart kütüphanesi kullanılır |
| İnternet / API anahtarı | **Gerekmez.** Sistem çevrimdışı çalışır (yerel embedding + sahte LLM) |

## 2. Kurulum

```bash
git clone https://github.com/beyanhassani/smart_health_triage.git
cd smart_health_triage
```

Sanal ortam isteğe bağlıdır (kurulacak paket olmadığı için gerekli değildir):

```bash
python -m venv .venv
# Linux / macOS:  source .venv/bin/activate
# Windows (cmd):  .venv\Scripts\activate
```

## 3. Testleri çalıştırma

```bash
python -m unittest discover -v
```

Beklenen son satırlar:

```
Ran 117 tests in 0.0xxs

OK
```

Ayrıntılar için bkz. [TEST.md](TEST.md).

## 4. Demoyu ve uygulamayı çalıştırma

Hazır senaryo:

```bash
python demo.py
```

Demo beş bölümden oluşur:

1. Dört şikâyetin triage sonucu (RAG + kritik semptom güvenlik ağı) ve randevu türü (Factory Method)
2. Facade ile randevu oluşturma, onaylama ve bildirimler (Observer)
3. Geçersiz durum geçişinin reddedilmesi
4. Tıbbi kayda rol tabanlı erişim ve tembel yükleme (Proxy)
5. Aynı şikâyet için farklı ciddiyet politikası (Strategy)

Kendi şikâyetinizi yazabileceğiniz etkileşimli uygulama:

```bash
python main.py
```

Uygulama önce adınızı ve e-postanızı, sonra **bildirim kanalını** sorar (ekran, SMS veya e-posta; SMS ve e-posta sahte harici servislerdir ve Adapter üzerinden çalışır). Ardından bir menü gösterir:

| Seçim | Ne yapar |
|---|---|
| 1 | Şikâyet yazarsınız; sistem klinik ve randevu türünü belirler, randevuyu oluşturur ve onaylayıp onaylamayacağınızı sorar (e/h) |
| 2 | Tıbbi kaydı bir rolle (doktor, hasta, başka hasta, yönetici) görüntülemeyi dener |
| 3 | Ciddiyet skoru politikasını değiştirir |
| 4 | Son işlemi geri alır (Command) |
| 5 | İşlem geçmişini listeler |
| 6 | Birden çok klinikte art arda randevu içeren bir check-up paketi oluşturur; paket tek randevu gibi onaylanır, iptal edilir veya geri alınır (Composite) |
| 7 | Randevu raporu alır: metin, CSV veya HTML (Template Method) |
| q | Çıkış |

Denemek için örnek şikâyetler:

- `Kalbim çok hızlı çarpıyor ve başım dönüyor` → kardiyoloji, genel randevu
- `Şiddetli göğüs ağrısı var` → doğrudan acil (RAG'e sorulmaz)
- `Şiddetli karın ağrısı ve mide bulantısı var` → varsayılan politikada genel randevu; 3 numaralı menüden **Conservative** seçip tekrar yazarsanız acil çıkar

Check-up paketini denemek için: menüden **6** seçip `1,2,3` yazın (kardiyoloji, dahiliye, ortopedi); üç randevu art arda planlanır ve paket tek seferde onaylanır. Ardından **7** ile raporu üç biçimde alabilirsiniz.

Geri almayı denemek için: bir şikâyet yazıp randevuyu onaylayın, sonra menüden **4** seçin; randevu tekrar "beklemede" durumuna döner ve hasta ile doktora bildirim gider.

## 5. Kodda kullanım örneği

```python
from health.app import create_rag_system
from health.domain import Patient

facade, notifier, engine = create_rag_system()
hasta = Patient("p1", "Ali", 30, "ali@mail.com")

randevu = facade.request_appointment(hasta, "Kalbim çok hızlı çarpıyor ve başım dönüyor")
print(randevu.describe())

facade.confirm_appointment(randevu.appointment_id, "Lütfen 10 dk erken geliniz")
for bildirim in notifier.sent:
    print(bildirim.recipient, "->", bildirim.message)
```

## 6. Sık karşılaşılan sorunlar

| Sorun | Çözüm |
|---|---|
| `python` komutu bulunamıyor | Linux/macOS'ta `python3`, Windows'ta `py` deneyin |
| Windows konsolunda Türkçe karakterler bozuk görünüyor | cmd: `set PYTHONUTF8=1` · PowerShell: `$env:PYTHONUTF8=1`, sonra komutu tekrar çalıştırın |
| `ModuleNotFoundError: No module named 'health'` | Komutları deponun kök dizininden (`health/` klasörünün bulunduğu yer) çalıştırın |
| Beklenmedik sözdizimi / tip hataları | Python sürümünüz eski olabilir; `python --version` ile kontrol edin (3.11+ önerilir) |

## 7. Dizin yapısı

```
health/domain/      enum'lar, değiştirilemez veri modelleri, hata tipleri
health/interfaces/  tüm soyutlamalar (ABC / Protocol)
health/patterns/    factory, proxy, observer, facade, strategy, command, adapter gerçeklemeleri
health/services/    alt sistem servisleri (triage, randevu, bildirim)
health/external/    harici SMS / e-posta servis taklitleri (Adapter için)
health/ai/          RAG motoru (embedding, vektör deposu, bilgi tabanı, sahte LLM)
health/app.py       composition root (somut sınıfların birleştirildiği yer)
tests/              unittest testleri
demo.py             uçtan uca gösterim
main.py             etkileşimli uygulama
```
