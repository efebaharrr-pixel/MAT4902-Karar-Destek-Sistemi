# MAT 4902 Jüri Savunma Rehberi

**Hazırlayan:** Efe Bahar (090220318)
**Danışman:** Prof. Dr. Fatma Özdemir
**Teslim Tarihi:** 03.01.2027
**Canlı Sistem:** https://mat4902-aluminyum-dss.streamlit.app/
**Sayısal Kaynak (SSOT):** `../_build/results.json` (`{{run_date}}`, `seed={{seed}}`, `N={{scenario_count}}`, {{market_mode}}, `P₀ = {{last_price}}/ton`)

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
> "Toplam maliyet fonksiyonumuz satın alma, elde tutma, sabit sipariş ve stoksuzluk cezasından oluşuyor. Amaç fonksiyonu J(Q), beklenen maliyet ile CVaR (%95)’in α ağırlıklı birleşimidir. α = 0 iken satın alma terimi P₀(1+i)D, Q’dan bağımsız olduğu için enflasyon dağılımı optimum Q*’ı değiştirmez. Bu teorem CVaR yönünü öngörmez; risk ölçüleri örnekleme ve dağılıma göre artabilir de azalabilir de. α > 0 iken CVaR kuyruk bileşimi Q kararını etkileyebilir."

### Slayt 5 — 4 Katmanlı Sistem Mimarisi *(~35 sn)*
> "Yazılım dört bağımsız katmandan oluşuyor: `app.py` arayüz ve state yönetimini, `data_loader.py` piyasa verisi ve fallback hattını, `simulation_engine.py` saf NumPy hesap çekirdeğini, `test_project.py` ve `test_app.py` ise otomatik doğrulamayı üstleniyor. Hesap motoru arayüzden tamamen ayrıldığı için hem birim test edilebilir hem de yeniden kullanılabilir durumda."

### Slayt 6 — Veri Hattı ve Sayısal Mühendislik *(~40 sn)*
> "Canlı erişim varsa Yahoo Finance üzerinden 5 yıllık aylık `ALI=F` COMEX vadeli verisi çekiliyor; veri kaynağı hatasında sistem uyarı etiketiyle 36 aylık sabit tarihli yerel referans seriye düşüyor. Yedek seri resmi LME veya TÜİK verisi değildir. Kaynak hatasının teknik ayrıntısı sunucu loguna yazılıyor. Sayısal tarafta CRN (`seed={{seed}}`), Normal–Student-t için eşleştirilmiş Gaussian yenilikler, vektörize NumPy ve `np.partition` kullandım."

### Slayt 7 — Doğrulama, Güvenilirlik ve Performans *(~35 sn)*
> "Güncel doğrulama zincirinde `pytest -v` sonucu {{tests_passed}}/{{tests_total}} test geçti ({{tests_project}} sayısal motor, {{tests_app}} Streamlit AppTest). `N = {{scenario_count}}` senaryo ve 5 seviyeli stres analiziyle ortalama süre **{{benchmark_mean}} ms** (±{{benchmark_std}} ms) ölçüldü."

### Slayt 8 — Canlı Sistem Görünümü *(~35 sn)*
> "Bu, Streamlit Community Cloud’dan {{capture_date}} tarihinde alınmış arayüz görüntüsüdür. Görseldeki canlı fiyat ve KPI değerleri o tarihteki anlık durumu gösterir; bugünkü canlı değer veya yerel deney sonucu değildir. Fiyat değişmezliği analitik olarak yalnızca α = 0 için geçerlidir; α = 0,50 altında aynı Q* çıkması genel bir garanti değildir."

### Slayt 9 — 3 Hazır Senaryo Karşılaştırma Tablosu *(~45 sn)*
> "Tabloda üç hazır senaryonun güncel deney kaynağındaki sonuçları yer alıyor. Klasik EOQ {{eoq}} ton. Baz Piyasa’da Q* = {{base_q}} ton ve EOQ farkı {{base_gap}} ({{base_gap_pct}}). Kriz / Kalın Kuyruk senaryosunda Q* = {{crisis_q}} ton, EOQ farkı {{crisis_gap}} ({{crisis_gap_pct}}). Riskten Kaçınan Yönetim’de Q* = {{risk_q}} ton; risk primi {{risk_premium}}. Kriz senaryosu birden fazla parametreyi birlikte değiştirdiği için farkı yalnızca Student-t’ye atfetmiyorum."

### Slayt 10 — Teslimat Gecikmesi Stres Analizi *(~35 sn)*
> "Baz Piyasa’daki 15 günlük ortalama teslimat çevresinde {{stress_lead_low}}–{{stress_lead_high}} gün arasında 5 seviyeli stres testi yaptık. Ortak uniform örnekleri ters-CDF Poisson dönüşümüne verildi. Uç seviyelerde Q* {{stress_q_low}} tondan {{stress_q_high}} tona, CVaR %95 {{stress_cvar_low}}’dan {{stress_cvar_high}}’ye değişti. Bunlar mevcut seed ve senaryo örneklemindeki sonuçlardır."

### Slayt 11 — Kısıtlar ve Gelecek Çalışmalar *(~35 sn)*
> "Modelin dürüst kısıtları şunlar: tek ürün ve tek dönem yapısı, `ALI=F` vadeli fiyat ile fiziki LME nakit/prim/kur farkı, sabit elde tutma maliyeti `h` ve depo/bütçe kısıtının olmaması. Gelecek çalışmalarda fiyata bağlı dinamik `h(P_t)`, çok dönemli `(s, S)` politikası, kısıtlı GA/PSO optimizasyonu, LME/TCMB EVDS entegrasyonu ve ML/LSTM parametre tahmini hedeflenebilir."

### Slayt 12 — Sonuç ve Canlı Sistem Erişimi *(~30 sn)*
> "Özetle, MAT 4901’deki prototipten test edilmiş, hızlı ve canlı yayında çalışan bir karar destek sistemine geçtik. Sağdaki QR kod ve bağlantıdan uygulamayı hemen açabilirsiniz. Dinlediğiniz için teşekkür ederim; dilerseniz 2 dakikalık canlı demo veya sorularınızla devam edebilirim."

---

## 2. Canlı Demo Akışı (2–3 Dakika) + Çevrimdışı B-Planı

### Ana Akış (`https://mat4902-aluminyum-dss.streamlit.app/`)
1. **Açılış kontrolü (20 sn):** Yeşil canlı `ALI=F` banner’ını ve sol paneldeki 13 kontrolü gösterin. "Piyasa verisi saatlik önbellekle çekiliyor; kesintide yerel referans seriye düşüyor."
2. **Baz Piyasa Senaryosu (30 sn):** `Hazır senaryo` → `Baz Piyasa Senaryosu`. `Q* = {{base_q}} ton`, `EOQ = {{eoq}} ton` ve konveks maliyet eğrisini gösterin.
3. **Kriz / Kalın Kuyruk Senaryosu (40 sn):** `Hazır senaryo` → `Kriz / Kalın Kuyruk Senaryosu`. Student-t, uzun teslimat ve yüksek oynaklık ayarlarının birlikte değiştiğini; Q* = {{crisis_q}} ton sonucunun tek başına Student-t etkisi olmadığını vurgulayın.
4. **Riskten Kaçınan Yönetim (40 sn):** `Hazır senaryo` → `Riskten Kaçınan Yönetim`. `BASE_DEFAULTS` ile önceki kriz parametrelerinin sıfırlandığını, `J(Q)` ve `E[TC(Q)]` ayrışmasını, Q* kaymasının {{base_q}} → {{risk_q}} ton olduğunu gösterin.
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
   **Yanıt:** `TC(Q)` içindeki satın alma terimi `P₀(1+i)D`, karar değişkeni `Q`’dan tamamen bağımsızdır. Beklenen değer alındığında bu terim `Q`'ya göre türevden düşer; bu nedenle `α = 0` iken enflasyon dağılımı `Q*`'ı değiştirmez. VaR/CVaR değerlerinin yönü ise dağılıma ve örnekleme bağlıdır; artış garanti değildir. `α > 0` iken CVaR optimumu değiştirebilir; bu deneyde riskten kaçınan senaryonun Q* değeri Baz Piyasa’ya göre yükselmiştir.

2. **Soru: Kullandığınız `ALI=F` verisi Türkiye’deki bir üretici için neden birebir maliyet değildir?**
   **Yanıt:** `ALI=F`, COMEX vadeli alüminyum fiyatıdır (USD/ton). Gerçek fabrika maliyetinde buna ek olarak LME nakit fiyatı ile vadeli farkı, bölgesel teslim primi (*premium*), navlun, gümrük ve USD/TRY kur riski vardır. Bu nedenle sistemin raporunda ve arayüzünde bu sınır açıkça belirtilmiştir; yerel fallback serinin ise resmi LME/TÜİK verisi olmadığı etiketlenmiştir.

3. **Soru: Riskten Kaçınan Yönetim’de (`α = 0,50`) risk primi neyi ifade ediyor?**
   **Yanıt:** Risk primi `J(Q*) − E[TC(Q*)] = α·(CVaR₉₅(Q*) − E[TC(Q*)])` olarak tanımlanır. Bu, ek operasyonel harcama değil, amaç fonksiyonundaki risk ağırlıklı farktır. Bu çalıştırmada risk primi {{risk_premium}}; Baz Piyasa’ya göre beklenen maliyet farkı {{risk_expected_delta}}, CVaR farkı (Baz − Riskten Kaçınan) {{risk_cvar_delta}} olarak hesaplandı.

4. **Soru: CRN ve ters-CDF Poisson neden önemlidir?**
   **Yanıt:** Farklı Q adaylarında veya λL stres düzeylerinde yeni rastgele sayılar üretmek Monte Carlo gürültüsünü artırır. Q adayları ve stres düzeyleri aynı senaryo dizilerini kullanır; Normal–Student-t kıyasında Gaussian yenilikler ortaktır ve t örnekleri ki-kare ölçeğiyle eşleştirilir. `seed={{seed}}` ile aynı girdiler tekrarlanabilir; sonuçlar analitik anlamda yüzde 100 gerçeklik değil, sabit örnekleme altında deterministiktir.

5. **Soru: Student-t dağılımında neden `√(3/5)` ölçek faktörü kullandınız?**
   **Yanıt:** Serbestlik derecesi `ν = 5` olan standart Student-t dağılımının varyansı `ν/(ν − 2) = 5/3`’tür. Şoku `√(3/5)` ile çarparak teorik varyansı 1'e ölçekliyoruz. Sonlu örneklem varyansı tam 1 olmak zorunda değildir; kriz presetindeki sonuçlar ayrıca talep, oynaklık ve teslimat değişikliklerini de içerir.

6. **Soru: CVaR hesabında `np.sort` yerine neden `np.partition` tercih ettiniz?**
   **Yanıt:** En kötü %5’lik `k = ⌈0,05·N⌉` senaryonun ortalaması için tüm diziyi tam sıralamak gerekmez. `np.sort` ortalama `O(N log N)` zaman alırken, kısmi seçim yapan `np.partition` ortalama `O(N)` karmaşıklıktadır. Aynı sonucu ürettiği `test_project.py` içinde skaler `np.sort` referansıyla `np.allclose` düzeyinde doğrulanmıştır.

7. **Soru: Dinamik `build_quantity_grid` hangi problemi çözdü?**
   **Yanıt:** Sabit bir `Q ∈ [1, 2.000]` ızgarası, `μ_D = 10.000` veya `λ_L = 90` gün gibi senaryolarda optimumun sağ sınırda kesilmesine ve `Q = 1` noktasındaki `K·D/Q` patlaması nedeniyle grafik ekseninin ezilmesine yol açıyordu. Dinamik ızgara `max(2.000; 2,5·EOQ; 2,5·μ_D·λ_L/30)` üst sınırına kadar alt bölgede `geomspace`, üst bölgede `linspace` ile 80–120 dengeli aday üretir.

8. **Soru: Elde tutma maliyeti `h` neden sabit; fiyata bağlı `h(P_t)` olsaydı ne değişirdi?**
   **Yanıt:** Mevcut modelde sadelik ve MAT 4901 sürekliliği için `h` sabit alındı. Finansman ve sermaye maliyeti gerçekte birim fiyatla orantılı olduğundan `h(P_t) = r·P_0(1+i)` şeklinde modellenirse, `α = 0` iken bile enflasyon bekleyişi `h` üzerinden `Q*`’ı küçültme yönünde etkiler. Bunu gelecek çalışma ekseni olarak raporladık.

9. **Soru: Canlı Yahoo Finance kaynağı kullanılamazsa kullanıcı ne görür ve sistem çöker mi?**
   **Yanıt:** Kaynak hatasında `data_loader.py` 36 aylık yerel referans seriyi döndürür; arayüz uyarı etiketi gösterir, teknik hata ayrıntısı sunucu loguna yazılır. Boş, kısa veya geçersiz fiyat serileri de fallback'e gider. Bu seri resmi LME/TÜİK verisi değildir; özel senaryo girişi de kullanılabilir.

10. **Soru: Bu modeli gerçek bir sanayi fabrikasında devreye almak için ilk hangi kısıtlar eklenmelidir?**
    **Yanıt:** İlk olarak depo hacmi, işletme sermayesi bütçesi ve tedarikçi minimum sipariş miktarı (MOQ) kısıtları eklenmelidir. Ardından tek dönemlik yapıdan çok dönemli `(s, S)` politikasına geçilmeli, `h(P_t)` fiyat bağımlılığı tanımlanmalı ve LME/TCMB EVDS üzerinden kur riski ile çoklu hammadde korelasyonu entegre edilmelidir.
