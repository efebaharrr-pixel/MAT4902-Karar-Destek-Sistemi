Canlı demo: [Alüminyum Tedarik DSS](https://mat4902-aluminyum-dss.streamlit.app/)

# MAT 4902 | Alüminyum Tedarik Stokastik Karar Destek Sistemi

Talep, fiyat değişimi ve stokastik teslimat süresi belirsizliği altında sipariş miktarını değerlendiren Türkçe bir Streamlit uygulaması. Sistem, beklenen maliyet ile %95 kuyruk riskini birlikte inceleyerek sipariş kararı, EOQ karşılaştırması ve teslimat stresi sonuçları üretir. Tüm parasal değerler USD/ton birim fiyatı üzerinden raporlanır.

## Mimari

Proje dört mantıksal katmana ayrılır:

1. **Arayüz ve senaryo yönetimi:** `app.py` Streamlit kontrollerini, KPI'ları, grafik sunumunu ve rapor dışa aktarımını yürütür.
2. **Piyasa verisi:** `data_loader.py`, Yahoo Finance `ALI=F` aylık verisini yükler; erişim veya veri doğrulama sorunu olduğunda açıklamalı yerel referans serisini döndürür. Arayüz yüklemeyi bir saat önbellekte tutar.
3. **Stokastik hesap motoru:** `simulation_engine.py`, ortak senaryoları üretir; maliyet, Mean–CVaR optimumu, VaR/CVaR ve beş seviyeli teslimat stresini hesaplar.
4. **Doğrulama ve yeniden üretilebilirlik:** `test_project.py` sayısal modeli, `test_app.py` arayüz ve kullanıcı akışlarını sınar. Sabit `seed=42` aynı girdilerle sonuçların tekrarlanmasını sağlar.

## Matematiksel Model

Sipariş miktarı $Q$ için toplam maliyet:

$$
TC(Q)=P_0(1+i)D+h\frac{Q}{2}+K\frac{D}{Q}+c_s\max(0,L_D-Q),
\qquad L_D=D\frac{L}{30}.
$$

Talep $D$ normal, teslimat süresi $L$ Poisson dağılımlıdır. Fiyat değişim şoku normal veya varyansı 1'e ölçeklenmiş Student-t($df=5$) seçilebilir. Aday siparişler aynı seed ile üretilen ortak rastgele sayılar (CRN) senaryolarını kullanır. Karar ölçütü:

$$
J(Q)=(1-\alpha)E[TC(Q)]+\alpha\,CVaR_{95}(Q),
\qquad Q^*=\arg\min_Q J(Q),\quad 0\leq\alpha\leq1.
$$

$\alpha=0$ beklenen maliyet minimizasyonu, $\alpha>0$ ise kuyruk riskine ağırlık veren Mean–CVaR yönetimidir. VaR %95 maliyet dağılımının %95 kantili; CVaR %95 en kötü %5 senaryonun ortalamasıdır.

## Hazır Senaryolar

- **Baz Piyasa Senaryosu:** Güncel piyasa/referans girdileri, normal dağılım ve $\alpha=0$.
- **Kriz / Kalın Kuyruk Senaryosu:** Student-t fiyat şoku, artırılmış oynaklık ve 45 günlük teslimat süresi.
- **Riskten Kaçınan Yönetim:** $\alpha=0.50$ ile Mean–CVaR optimizasyonu.

Bir senaryoyu seçtikten sonra tüm model parametreleri elle değiştirilebilir. Canlı veri erişilemezse uygulama açıkça etiketlenmiş yaklaşık yerel seriyle çalışır; bu seri resmi LME/TÜİK fiyatı değildir.

## Yerel Çalıştırma

Python 3.11 veya 3.12 ile proje klasöründe:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Tarayıcı: `http://127.0.0.1:8502`

Testler:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Streamlit Community Cloud

GitHub deposunda `main` dalını ve ana dosya olarak `app.py`'yi seçin. `requirements.txt` çalışma zamanı bağımlılıklarını, `.streamlit/config.toml` ise uygulama temasını tanımlar. Harici kimlik bilgisi gerekmez; Yahoo Finance erişimi başarısız olursa uygulama yerel referans serisiyle açılır.

Yönetici CSV'si UTF-8 BOM kodlamasıyla model girdilerini, Q*, EOQ, beklenen maliyet, VaR/CVaR, tasarruf ve risk primini içerir. TXT raporu aynı sonuçlara ek olarak veri durumu açıklamasını verir.
