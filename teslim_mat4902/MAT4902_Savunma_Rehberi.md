# MAT 4902 Jüri Savunma Rehberi

**Hazırlayan:** Efe Bahar (090220318)  
**Danışman:** Prof. Dr. Fatma Özdemir  
**Teslim Tarihi:** 03.01.2027  
**Canlı Sistem:** https://mat4902-aluminyum-dss.streamlit.app/  
**Sayısal Kaynak (SSOT):** `_build/results.json` (`18.12.2026`, `seed=42`, `N=10.000`, yerel 36 aylık USD/ton referans seri, `P₀ = $2.550,00/ton`)

---

## 1. Slayt Bazlı Konuşma Notları (Slayt Başına 30–45 Saniye)

Toplam sunum süresi yaklaşık **7–8 dakika** (+2–3 dakika canlı demo).

### Slayt 1 — Kapak *(~30 sn)*
> "Sayın jüri üyeleri, hoş geldiniz. Ben Efe Bahar. Prof. Dr. Fatma Özdemir danışmanlığında yürüttüğüm MAT 4902 bitirme projemde, emtia piyasalarındaki fiyat, talep ve teslimat riskleri altında stokastik envanter optimizasyonu yapan web tabanlı bir Karar Destek Sistemi geliştirdim. Sunumda modelin matematiksel yapısını, yazılım mimarisini, doğrulama sonuçlarını ve canlı uygulamasını özetleyeceğim."

### Slayt 2 — Problem ve Amaç *(~35 sn)*
> "Endüstriyel alüminyum tedarikinde klasik EOQ modeli sabit talep, sabit fiyat ve kesin teslimat süresi varsaydığı için özellikle kriz dönemlerinde kuyruk riskini görmezden gelir. Bu projede talep, emtia enflasyonu ve teslimat süresini eşzamanlı stokastik olarak modelledim. Sadece ortalama maliyeti değil, en kötü yüzde 5 senaryonun ortalaması olan CVaR (%95) ölçütünü de optimize eden etkileşimli bir karar aracı sundum."

### Slayt 3 — MAT 4901’den MAT 4902’ye Geçiş *(~40 sn)*
> "Bu çalışma MAT 4901’in doğrudan devamıdır. İlk dönemde MATLAB’de TL bazlı, sabit teslimatlı ve yalnızca beklenen maliyeti minimize eden bir prototip kurmuştuk; Q* = 300 birim ve 529.903,80 TL bulmuştuk. MAT 4902’de sistemi 4 katmanlı Python/Streamlit web uygulamasına taşıdım. Bölüm 5.1’deki dört öneriden stokastik teslimat süresi ve kalın kuyruklu Student-t dağılımını bu dönemde tamamladım; ML/LSTM tahmini ile kısıtlı GA/PSO optimizasyonunu ise gelecek çalışmaya bıraktım."

### Slayt 4 — Matematiksel Model ve α = 0 vs. α > 0 *(~45 sn)*
> "Toplam maliyet fonksiyonumuz satın alma, elde tutma, sabit sipariş ve stoksuzluk cezasından oluşuyor. Amaç fonksiyonu J(Q), beklenen maliyet ile CVaR (%95)’in α ağırlıklı birleşimidir. Burada kritik bir analitik nokta var: α = 0 iken satın alma terimi P₀(1+i)D karar değişkeni Q’dan bağımsızdır. Bu yüzden enflasyon şoku veya Student-t dağılımı Q* kararını değiştirmez; sadece VaR ve CVaR bütçe riskini yükseltir. α > 0 seçildiğinde ise kuyruk riski doğrudan Q*’ı sağa kaydırarak güvenlik stoğu tamponu oluşturur."

### Slayt 5 — 4 Katmanlı Sistem Mimarisi *(~35 sn)*
> "Yazılım dört bağımsız katmandan oluşuyor: `app.py` arayüz ve state yönetimini, `data_loader.py` piyasa verisi ve fallback hattını, `simulation_engine.py` saf NumPy hesap çekirdeğini, `test_project.py` ve `test_app.py` ise otomatik doğrulamayı üstleniyor. Hesap motoru arayüzden tamamen ayrıldığı için hem birim test edilebilir hem de yeniden kullanılabilir durumda."

### Slayt 6 — Veri Hattı ve Sayısal Mühendislik *(~40 sn)*
> "Canlı erişim varsa Yahoo Finance üzerinden 5 yıllık aylık `ALI=F` COMEX vadeli verisi çekiliyor; ağ veya SSL hatası olursa sistem uyarı etiketiyle 36 aylık yerel referans seriye düşüyor. Bu yedek serinin resmi LME veya TÜİK verisi olmadığını özellikle belirtiyoruz. Sayısal tarafta CRN (`seed=42`), vektörize NumPy broadcasting, O(N) karmaşıklıklı `np.partition` ile CVaR, ters-CDF Poisson teslimat süresi ve dinamik `build_quantity_grid` kullandım."

### Slayt 7 — Doğrulama, Güvenilirlik ve Performans *(~35 sn)*
> "Sistemin güvenilirliği `pytest -v` ile sınandı ve 22 testin tamamı (13 sayısal motor + 9 Streamlit AppTest) hatasız geçti. `N = 10.000` senaryo ve 5 seviyeli teslimat stresi birlikte çalıştırıldığında ortalama süre **164,46 ms** (±5,41 ms) olarak ölçüldü. Bu hız, canlı web arayüzünde anlık senaryo karşılaştırması için oldukça yeterli."

### Slayt 8 — Canlı Sistem Görünümü *(~35 sn)*
> "Burada Streamlit Community Cloud’daki canlı uygulamanın bugünkü ekran görüntüsünü görüyorsunuz. Bulut ortamı Yahoo Finance’e eriştiği için `ALI=F` canlı fiyatı `P₀ = $2.817,25/ton` olarak geldi. Rapor tablolarımızda ise yerel ortam kısıtı nedeniyle `P₀ = $2.550/ton` referans seri kullanıldı. Buna rağmen Riskten Kaçınan Yönetim senaryosunda iki modda da **Q* = 474 ton** ve EOQ tasarrufu **$19.595** çıktı; bu da analitik değişmezliğin deneysel kanıtıdır."

### Slayt 9 — 3 Hazır Senaryo Karşılaştırma Tablosu *(~45 sn)*
> "Tabloda üç hazır senaryonun yerel referans seri üzerindeki sonuçları yer alıyor. Klasik EOQ tüm senaryolarda 223,61 ton. Baz Piyasa’da Q* = 404,70 ton ve EOQ’ya göre $20.106 (%1,54) tasarruf var. Kriz / Kalın Kuyruk senaryosunda 45 günlük teslimat ve Student-t şokuyla Q* = 1.130 tona sıçrıyor ve EOQ’ya karşı **$240.988 (%15,65)** tasarruf sağlanıyor. Riskten Kaçınan Yönetim’de (α = 0,50) Q* = 474,26 tona çıkıyor; risk primi $277.098."

### Slayt 10 — Teslimat Gecikmesi Stres Analizi *(~35 sn)*
> "Baz Piyasa’daki 15 günlük teslimat süresi etrafında 7,5 ile 22,5 gün arasında 5 seviyeli stres testi yaptık. Aynı uniform örneklemle ters-CDF Poisson kullandığımız için eğriler tamamen monoton ve gürültüsüz. Teslimat süresi 3 katına çıktığında optimum sipariş miktarı 265,14 tondan 590,00 tona, CVaR (%95) ise $1,83 milyondan $1,85 milyona yükseliyor."

### Slayt 11 — Kısıtlar ve Gelecek Çalışmalar *(~35 sn)*
> "Modelin dürüst kısıtları şunlar: tek ürün ve tek dönem yapısı, `ALI=F` vadeli fiyat ile fiziki LME nakit/prim/kur farkı, sabit elde tutma maliyeti `h` ve depo/bütçe kısıtının olmaması. Gelecek çalışmalarda fiyata bağlı dinamik `h(P_t)`, çok dönemli `(s, S)` politikası, kısıtlı GA/PSO optimizasyonu, LME/TCMB EVDS entegrasyonu ve ML/LSTM parametre tahmini hedeflenebilir."

### Slayt 12 — Sonuç ve Canlı Sistem Erişimi *(~30 sn)*
> "Özetle, MAT 4901’deki prototipten test edilmiş, hızlı ve canlı yayında çalışan bir karar destek sistemine geçtik. Sağdaki QR kod ve bağlantıdan uygulamayı hemen açabilirsiniz. Dinlediğiniz için teşekkür ederim; dilerseniz 2 dakikalık canlı demo veya sorularınızla devam edebilirim."

---

## 2. Canlı Demo Akışı (2–3 Dakika) + Çevrimdışı B-Planı

### Ana Akış (`https://mat4902-aluminyum-dss.streamlit.app/`)
1. **Açılış kontrolü (20 sn):** Yeşil canlı `ALI=F` banner’ını ve sol paneldeki 13 kontrolü gösterin. "Piyasa verisi saatlik önbellekle çekiliyor; kesintide yerel referans seriye düşüyor."
2. **Baz Piyasa Senaryosu (30 sn):** `Hazır senaryo` → `Baz Piyasa Senaryosu`. `Q* ≈ 405 ton`, `EOQ = 224 ton` ve konveks maliyet eğrisi ile histogramı işaret edin.
3. **Kriz / Kalın Kuyruk Senaryosu (40 sn):** `Hazır senaryo` → `Kriz / Kalın Kuyruk Senaryosu`. `Student-t`, `λL = 45 gün` ve `σi = 0,200` değişimini vurgulayın. `Q* = 1.130 ton` sıçramasını ve sağdaki kalın kuyruk uzamasını gösterin.
4. **Riskten Kaçınan Yönetim (40 sn):** `Hazır senaryo` → `Riskten Kaçınan Yönetim`. Önceki kriz parametrelerinin `BASE_DEFAULTS` sayesinde otomatik sıfırlandığını vurgulayın. `J(Q)` kesikli eğrisi ile `E[TC(Q)]` ayrışmasını ve `Q*`'ın `405 → 474 ton` kaymasını gösterin.
5. **Stres Testi ve Dışa Aktarım (30 sn):** Aşağı kaydırıp 5 seviyeli teslimat gecikmesi grafiğini ve `Yönetici özeti CSV indir` (UTF-8 BOM) / `Özet raporu TXT indir` butonlarını gösterin.

### Streamlit Uyku Modu ve Çevrimdışı B-Planı
- **Savunmadan 5 dakika önce:** Canlı linki tarayıcıda açıp uyanık olduğundan emin olun.
- **Uyku ekranı gelirse:** *"Yes, get this app back up!"* butonuna tıklayın; ~30–60 saniye beklerken Slayt 8’deki ekran görüntüsüyle KPI’ları anlatın.
- **İnternet yoksa / API kesikse (Yerel B-Planı):** Proje klasöründe şu komutu çalıştırın:
  ```powershell
  .\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
  ```
  Tarayıcıda `http://127.0.0.1:8502` açılır. `data_loader.py` internet olmasa da 36 aylık yerel referans seriyle uygulamayı hatasız başlatır.
- **Bilgisayar da kullanılamazsa:** Raporun Şekil 7’si ve Sunumun Slayt 8–10’u üzerinden sabit görsellerle devam edin.

---

## 3. 10 Zor Jüri Sorusu ve Net Yanıtlar

1. **Soru: `α = 0` iken enflasyon şoku veya Student-t dağılımı neden `Q*` kararını değiştirmiyor?**  
   **Yanıt:** `TC(Q)` içindeki satın alma terimi `P₀(1+i)D`, karar değişkeni `Q`’dan tamamen bağımsızdır. Beklenen değer lineer olduğundan `∂E[TC(Q)]/∂Q` türevinde bu terim sıfırlanır. Dolayısıyla `α = 0` iken `i` ve dağılım şekli sadece bütçe düzeyini (`VaR`/`CVaR`) yükseltir. `α > 0` olduğunda ise `CVaR₉₅` en kötü %5 kuyrukta `P₀(1+i)D` ile stoksuzluk cezasının çakışmasını cezalandırdığı için `Q*` doğrudan sağa kayar.

2. **Soru: Kullandığınız `ALI=F` verisi Türkiye’deki bir üretici için neden birebir maliyet değildir?**  
   **Yanıt:** `ALI=F`, COMEX vadeli alüminyum fiyatıdır (USD/ton). Gerçek fabrika maliyetinde buna ek olarak LME nakit fiyatı ile vadeli farkı, bölgesel teslim primi (*premium*), navlun, gümrük ve USD/TRY kur riski vardır. Bu nedenle sistemin raporunda ve arayüzünde bu sınır açıkça belirtilmiştir; yerel fallback serinin ise resmi LME/TÜİK verisi olmadığı etiketlenmiştir.

3. **Soru: Riskten Kaçınan Yönetim’de (`α = 0,50`) risk primi neden $277.098 gibi yüksek bir değer çıkıyor?**  
   **Yanıt:** Risk primi `J(Q*) − E[TC(Q*)] = α·(CVaR₉₅(Q*) − E[TC(Q*)])` olarak tanımlanır. Yani buradaki $277.098, ödenen fazladan bir operasyonel maliyet değil, en kötü %5 kuyruk sapmasının amaç fonksiyonuna yansıyan risk ağırlıklı karşılığıdır. Gerçekte katlanılan ilave beklenen maliyet sadece `$1.283.554,87 − $1.283.044,24 = $510,63`’tür; buna karşılık `CVaR₉₅` `$5.264,85` düşürülmüştür.

4. **Soru: CRN ve ters-CDF Poisson neden önemlidir?**  
   **Yanıt:** Farklı `Q` adaylarında veya farklı `λ_L` stres seviyelerinde yeni rastgele sayılar üretilirse Monte Carlo örnekleme gürültüsü gerçek maliyet farklarını maskeler. CRN ile tüm adaylarda aynı `(D, ε, U_L)` dizisini ve ters-CDF (`np.searchsorted`) dönüşümünü kullandığımızda teslimat süresi arttıkça eğriler pürüzsüz ve monoton kalır; `seed=42` ile sonuçlar yüzde 100 tekrarlanabilir olur.

5. **Soru: Student-t dağılımında neden `√(3/5)` ölçek faktörü kullandınız?**  
   **Yanıt:** Serbestlik derecesi `ν = 5` olan standart Student-t dağılımının varyansı `ν/(ν − 2) = 5/3`’tür. Normal ve Student-t senaryolarını aynı `σ_i` parametresiyle adil biçimde karşılaştırabilmek için şoku `√(3/5)` ile çarpıp varyansını tam `1` yaptık. Böylece gözlenen risk artışı yapay bir ölçek farkından değil, saf kalın kuyruk (basıklık) etkisinden gelir.

6. **Soru: CVaR hesabında `np.sort` yerine neden `np.partition` tercih ettiniz?**  
   **Yanıt:** En kötü %5’lik `k = ⌈0,05·N⌉` senaryonun ortalaması için tüm diziyi tam sıralamak gerekmez. `np.sort` ortalama `O(N log N)` zaman alırken, kısmi seçim yapan `np.partition` ortalama `O(N)` karmaşıklıktadır. Aynı sonucu ürettiği `test_project.py` içinde skaler `np.sort` referansıyla `np.allclose` düzeyinde doğrulanmıştır.

7. **Soru: Dinamik `build_quantity_grid` hangi problemi çözdü?**  
   **Yanıt:** Sabit bir `Q ∈ [1, 2.000]` ızgarası, `μ_D = 10.000` veya `λ_L = 90` gün gibi senaryolarda optimumun sağ sınırda kesilmesine ve `Q = 1` noktasındaki `K·D/Q` patlaması nedeniyle grafik ekseninin ezilmesine yol açıyordu. Dinamik ızgara `max(2.000; 2,5·EOQ; 2,5·μ_D·λ_L/30)` üst sınırına kadar alt bölgede `geomspace`, üst bölgede `linspace` ile 80–120 dengeli aday üretir.

8. **Soru: Elde tutma maliyeti `h` neden sabit; fiyata bağlı `h(P_t)` olsaydı ne değişirdi?**  
   **Yanıt:** Mevcut modelde sadelik ve MAT 4901 sürekliliği için `h` sabit alındı. Finansman ve sermaye maliyeti gerçekte birim fiyatla orantılı olduğundan `h(P_t) = r·P_0(1+i)` şeklinde modellenirse, `α = 0` iken bile enflasyon bekleyişi `h` üzerinden `Q*`’ı küçültme yönünde etkiler. Bunu gelecek çalışma ekseni olarak raporladık.

9. **Soru: Canlı Yahoo Finance API kesilirse kullanıcı ne görür ve sistem çöker mi?**  
   **Yanıt:** Hayır, çökmez. `data_loader.py` içindeki `try/except` yapısı boş seri, `n < 3`, pozitif olmayan fiyat ve ağ/SSL hatalarını yakalayarak 36 aylık yerel referans seriyi döndürür. Arayüzde yeşil canlı banner yerine sarı uyarı etiketi gösterilir ve kullanıcının elle parametre girmesi (`Özel Senaryo Girişi`) her zaman aktiftir.

10. **Soru: Bu modeli gerçek bir sanayi fabrikasında devreye almak için ilk hangi kısıtlar eklenmelidir?**  
    **Yanıt:** İlk olarak depo hacmi, işletme sermayesi bütçesi ve tedarikçi minimum sipariş miktarı (MOQ) kısıtları eklenmelidir. Ardından tek dönemlik yapıdan çok dönemli `(s, S)` politikasına geçilmeli, `h(P_t)` fiyat bağımlılığı tanımlanmalı ve LME/TCMB EVDS üzerinden kur riski ile çoklu hammadde korelasyonu entegre edilmelidir.
