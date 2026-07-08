# AlfaMachineMind

Endüstriyel makineler için dijital uzman mühendis platformu.

## Vizyon

AlfaMachineMind, endüstriyel makinelerin elektrik panosu içerisine yerleştirilecek mini PC üzerinde çalışan bir platformdur. Her makinenin kendine ait bir **Expert**'i (AI uzman chatbot) bulunur. Expert, makineyi bir insan mühendisin yaptığı gibi öğrenir, anlar ve çalışma ömrü boyunca o makinenin dijital uzmanı olarak görev yapar.

## Modüller

- **Commissioning (Öğrenme)**: TIA Portal proje dosyalarını, EPLAN projelerini ve teknik dokümanları analiz ederek makineyi öğrenir
- **Runtime (İzleme)**: PLC ile sürekli haberleşerek makineyi canlı olarak izler
- **Expert (AI Chatbot)**: Makine bilgisini kullanarak teknik sorulara uzman cevaplar verir

## Kurulum

```bash
# Sanal ortam oluştur
python -m venv venv
venv\Scripts\activate  # Windows

# Bağımlılıkları yükle
pip install -r requirements.txt
```

## Kullanım

### Commissioning (Öğrenme)
```bash
python src/main.py --input test_data/
```

## Gereksinimler

- Python 3.10+
- Siemens TIA Portal (test için PLCSIM)

## Lisans

Tescilli yazılım — Tüm hakları saklıdır.
