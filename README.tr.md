[English](README.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/izko-gold-price-api/main/docs/logo.svg" alt="izko-gold-price-api logo" width="140" height="140">
</p>

# izko-gold-price-api

[![CI](https://github.com/AtaCanYmc/izko-gold-price-api/actions/workflows/ci.yml/badge.svg)](https://github.com/AtaCanYmc/izko-gold-price-api/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/izko-gold-price-api.svg)](https://pypi.org/project/izko-gold-price-api/)
[![Homebrew Tap](https://img.shields.io/badge/Homebrew-AtaCanYmc%2Ftap-FBB040?logo=homebrew&logoColor=white)](https://github.com/AtaCanYmc/homebrew-tap)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

İzmir Kuyumcular Odası'nın (İZKO, `izko.org.tr`) altın ve döviz fiyatlarını temiz JSON olarak sunar. İZKO'nun bir API'si yoktur ve fiyatlar sayfaya JavaScript ile yüklenir. Bu paket sayfayı başsız Chromium ile okur ve `23.450,75` değerini `23450.75` sayısına çevirir. REST API, komut satırı aracı, Python kütüphanesi veya MCP sunucusu olarak kullanılabilir.

[Web sitesi](https://atacanymc.com.tr/izko-gold-price-api/) | [Belgeler](docs/README.md) | [Değişiklikler](CHANGELOG.md) | [Yol haritası](ROADMAP.md)

> [!WARNING]
> **Canlı veri çekme şu anda çalışmıyor.** İZKO fiyat sayfasını yeniledi (24.12.2026 tarihinde doğrulandı). Paketin okuduğu öğe kimlikleri artık sayfada yok; bu nedenle 0.2.0 sürümündeki istekler `504 UPSTREAM_TIMEOUT` ile sonuçlanıyor. Yeni sayfada dolar ve euro da yer almıyor. Ayrıntılar: [Upstream status](docs/architecture.md#upstream-status).

## İçindekiler

- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Yanıt](#yanıt)
- [Yapılandırma](#yapılandırma)
- [Sınırlar](#sınırlar)
- [Belgeler](#belgeler)
- [Geliştirme](#geliştirme)
- [Lisans](#lisans)

## Kurulum

Python 3.10 veya daha yeni bir sürüm gerekir.

```bash
pip install izko-gold-price-api
playwright install chromium
```

<details>
<summary>Homebrew</summary>

Homebrew, `playwright` komutunu `PATH` içine eklemez. Chromium'u indirmek için paketle gelen kopyayı çağırın.

```bash
brew install AtaCanYmc/tap/izko-gold-price-api
PLAYWRIGHT_NODEJS_PATH="$(brew --prefix node)/bin/node" \
  "$(brew --prefix izko-gold-price-api)/libexec/bin/playwright" install chromium
```

</details>

<details>
<summary>Docker</summary>

İmaj, Chromium'u ve gereken sistem kütüphanelerini içerir. Servis 5000 portunda çalışır.

```bash
git clone https://github.com/AtaCanYmc/izko-gold-price-api.git
cd izko-gold-price-api
make docker-build
make docker-run
```

</details>

## Kullanım

### REST API

```bash
izko-gold-price-api serve
curl -s http://127.0.0.1:5000/izko/bundle
```

`GET /izko/bundle` fiyatları döndürür. `GET /izko` tarayıcı açmadan sunucu ayarlarını döndürür. macOS'ta 5000 portunu AirPlay Alıcısı kullanıyor olabilir; bu durumda `serve` komutuna `--port 8080` ekleyin.

### Komut satırı

```bash
izko-gold-price-api scrape --pretty
izko-gold-price-api scrape --field Ceyrek
```

### Python

```python
from izko_gold_price_api import scrape

payload, status = scrape()
if status == 200:
    print(payload["priceList"]["Ceyrek"])
else:
    print(payload["code"], payload["error"])
```

### MCP sunucusu

Claude Desktop veya Cursor gibi bir MCP istemcisinin yapılandırmasına şunu ekleyin:

```json
{
  "mcpServers": {
    "izko-gold-price": {
      "command": "izko-gold-price-mcp"
    }
  }
}
```

Sunucuda iki araç (`get_izko_prices`, `get_izko_config`) ve iki kaynak (`izko://prices`, `izko://config`) bulunur. Tüm bayraklar ve parametreler [CLI ve MCP kılavuzunda](docs/cli-and-mcp.md) yer alır.

## Yanıt

Aşağıdaki değerler örnektir.

```json
{
  "priceList": {
    "14Ayar": 2150.0,
    "18Ayar": 2580.0,
    "22Ayar": 3180.0,
    "Ceyrek": 5720.0,
    "Cumhuriyet": 23450.0,
    "Dolar": 34.25,
    "Euro": 37.1,
    "GramAltin": 3180.0,
    "PaketliHas": 3505.0,
    "Tarih": "14:30:00",
    "Yarim": 11440.0,
    "Ziynet": 22880.0
  },
  "url": "https://www.izko.org.tr/Home/GuncelKur"
}
```

| Alan | Öğe kimliği | Anlamı |
| :--- | :--- | :--- |
| `22Ayar` | `#yirmiikiLabel` | 22 ayar altın |
| `18Ayar` | `#onsekizLabel` | 18 ayar altın |
| `14Ayar` | `#ondortLabel` | 14 ayar altın |
| `GramAltin` | `#gramLabel` | Gram altın |
| `Cumhuriyet` | `#ataLabel` | Cumhuriyet altını; bu öğe sayfanın hazır olduğunu da gösterir |
| `Ceyrek` | `#yeniceyrekLabel` | Yeni çeyrek altın |
| `Yarim` | `#yeniyarimLabel` | Yeni yarım altın |
| `Ziynet` | `#yenitamLabel` | Yeni tam ziynet altını |
| `PaketliHas` | `#ons` | Paketli has altın |
| `Dolar` | `#dolar` | USD/TRY kuru |
| `Euro` | `#euro` | EUR/TRY kuru |
| `Tarih` | `#clock` | Kaynak sayfadaki saat (metin) |

Öğe sayfada yoksa alan `null` olur. Sayı olmayan metinler metin olarak kalır. Hatalar `code` ve `error` içeren bir JSON nesnesi döndürür; tüm kodlar [API başvurusunda](docs/api-reference.md#http-status-codes) listelenir.

## Yapılandırma

Varsayılan değerleri ortam değişkenleriyle değiştirebilirsiniz:

| Değişken | Varsayılan | Amacı |
| :--- | :--- | :--- |
| `IZKO_HOST` | `127.0.0.1` | Sunucunun dinlediği adres |
| `IZKO_PORT` | `5000` | Sunucunun dinlediği port |
| `IZKO_DEBUG` | `false` | Flask hata ayıklama modu; üretimde kapalı tutun |
| `IZKO_TIMEOUT` | `10000` | Milisaniye cinsinden sayfa bekleme sınırı (100 ile 60000 arası) |
| `IZKO_CACHE_TTL` | `30` | Bir sonucun yeniden kullanılacağı saniye; `0` önbelleği kapatır |
| `IZKO_CONFIG_PATH` | Paketteki dosya | Kendi eksiksiz `config.json` dosyanızın yolu |

Kaynak adresini veya öğe kimliklerini değiştirmek için [`config.json`](src/izko_gold_price_api/config.json) dosyasını kopyalayıp düzenleyin, ardından `IZKO_CONFIG_PATH` ile kopyayı gösterin.

## Sınırlar

- Bu proje bağımsızdır, İZKO ile bağlantısı yoktur.
- İZKO, fiyatlarını bilgilendirme amaçlı tavsiye fiyatlar olarak yayımlar. Bunları işlem yapılabilir kotasyon olarak kullanmayın.
- Paket, sayfanın HTML yapısına bağlıdır ve bu yapı değiştiğinde çalışmaz.
- `serve` komutu Flask'ın geliştirme sunucusunu çalıştırır; kimlik doğrulama ve istek sınırı yoktur. Dışarıya açmadan önce [dağıtım kılavuzunu](docs/deployment.md) okuyun.

## Belgeler

Kılavuzlar İngilizcedir.

| Kılavuz | Kapsamı |
| :--- | :--- |
| [API başvurusu](docs/api-reference.md) | Uç noktalar, durum kodları, Python fonksiyonları, yapılandırma şeması |
| [CLI ve MCP](docs/cli-and-mcp.md) | Tüm komutlar, bayraklar, araçlar ve kaynaklar |
| [Mimari](docs/architecture.md) | Veri çekme akışı, önbellek, sayı çevirme, güvenlik sınırları |
| [Dağıtım](docs/deployment.md) | Docker, sürümler, PyPI yayını, web sitesi |

## Geliştirme

```bash
python3 -m venv venv
source venv/bin/activate
make install
make verify
```

Pull request açmadan önce [CONTRIBUTING.md](CONTRIBUTING.md) dosyasını okuyun. Güvenlik açıklarını [SECURITY.md](SECURITY.md) dosyasında anlatıldığı gibi özel olarak bildirin.

## Lisans

[MIT](LICENSE)
