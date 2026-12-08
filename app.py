import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(
    page_title="Öğrenci Psikolojik Destek Analizi",
    page_icon="📊",
    layout="wide",
)

# --- SABİTLER & AYARLAR ---
SHEET_LINKI = "https://docs.google.com/spreadsheets/d/1cqh3bQvydcs_zkb-vlM4AwL0M49uys20FXor4gwy1ew/edit?usp=sharing"

PUAN_HARITASI = {
    "Hiçbir Zaman": 0,
    "Nadiren": 1,
    "Bazen": 2,
    "Sık Sık": 3,
    "Her Zaman": 4,
}

# İlk 3 soru hariç, 4'ten 17'ye kadar 14 sorunun meta bilgileri
SORU_META = [
    {"kisa": "Hayali senaryolar kurma", "agirlik": 1.0, "boyut": "Sosyal Kaçınma & Dijital Kaçış"},
    {"kisa": "Sosyal ortamda fiziksel panik", "agirlik": 2.0, "boyut": "Klinik & Ağır Belirtiler"},
    {"kisa": "Tanıdık görünce yol değiştirme", "agirlik": 1.0, "boyut": "Sosyal Kaçınma & Dijital Kaçış"},
    {"kisa": "Oyun/dizi/sosyal medyaya gömülme", "agirlik": 1.0, "boyut": "Sosyal Kaçınma & Dijital Kaçış"},
    {"kisa": "Sessiz kalıp kendi kendine konuşma", "agirlik": 1.5, "boyut": "Varoluşsal Boşluk & İzolasyon"},
    {"kisa": "Göğse oturan boşluk hissi", "agirlik": 1.5, "boyut": "Varoluşsal Boşluk & İzolasyon"},
    {"kisa": "Zamanda sıkışma / dışarıdan izleme", "agirlik": 1.5, "boyut": "Varoluşsal Boşluk & İzolasyon"},
    {"kisa": "Mezuniyet sonrası yalnız gelecek", "agirlik": 1.5, "boyut": "Varoluşsal Boşluk & İzolasyon"},
    {"kisa": "Temel kişisel bakımı aksatma", "agirlik": 2.0, "boyut": "Klinik & Ağır Belirtiler"},
    {"kisa": "Bedene yabancılaşma / gerçek dışılık", "agirlik": 2.0, "boyut": "Klinik & Ağır Belirtiler"},
    {"kisa": "Duyguların kuruması / derin hissizlik", "agirlik": 2.0, "boyut": "Klinik & Ağır Belirtiler"},
    {"kisa": "Lisedeki samimiyeti bulamama", "agirlik": 1.0, "boyut": "Kampüs Bağ Kurma Sorunu"},
    {"kisa": "Kampüs iletişimlerini yapay bulma", "agirlik": 1.0, "boyut": "Kampüs Bağ Kurma Sorunu"},
    {"kisa": "Sosyalleşmeyi çıkar ilişkisi görme", "agirlik": 1.0, "boyut": "Kampüs Bağ Kurma Sorunu"},
]

SORU_AGIRLIKLARI = [m["agirlik"] for m in SORU_META]
MAKS_PUAN = sum(w * 4 for w in SORU_AGIRLIKLARI)  # 80.0

RENK_HARITASI = {
    "Ağır Psikolojik Desteğe Muhtaç": "#E63946",
    "Psikolojik Desteğe İhtiyacı Olabilir": "#F4A261",
    "Sağlıklı": "#2A9D8F",
}
SIRALI_DURUMLAR = list(RENK_HARITASI.keys())

LIKERT_RENKLERI = {
    "Hiçbir Zaman": "#2A9D8F",
    "Nadiren": "#8AB17D",
    "Bazen": "#E9C46A",
    "Sık Sık": "#F4A261",
    "Her Zaman": "#E63946",
}

# Hafif görsel iyileştirme (KPI kartları için)
st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.18);
        padding: 14px 18px;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def csv_linkine_cevir(url):
    sheet_id = url.split("/d/")[1].split("/")[0]
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"


def durum_belirle(puan, orta_esik, agir_esik):
    if puan >= agir_esik:
        return "Ağır Psikolojik Desteğe Muhtaç"
    elif puan > orta_esik:
        return "Psikolojik Desteğe İhtiyacı Olabilir"
    return "Sağlıklı"


def durum_rengi(deger):
    if deger == "Ağır Psikolojik Desteğe Muhtaç":
        return "background-color: #fde2e4; color: #9b1c26; font-weight: bold"
    elif deger == "Psikolojik Desteğe İhtiyacı Olabilir":
        return "background-color: #fef3dc; color: #9a5b00; font-weight: bold"
    return "background-color: #dcf5f1; color: #16635a; font-weight: bold"


def sirali_kategoriler(seri, oncelikli_sira):
    mevcut = [x for x in seri.dropna().unique() if str(x).strip() != ""]
    sirali = [k for k in oncelikli_sira if k in mevcut]
    ekstra = [k for k in mevcut if k not in sirali]
    return sirali + ekstra


# --- SOL PANEL (SİDEBAR) ---
with st.sidebar:
    st.header("⚙️ Analiz Kontrol Paneli")
    st.caption("Eşikleri değiştirerek anlık senaryo analizi yapabilirsin.")

    orta_esik = st.slider(
        "🟡 Destek Gerekebilir Eşiği (üstü)",
        min_value=10,
        max_value=40,
        value=25,
        step=1,
    )
    agir_esik = st.slider(
        "🔴 Ağır Destek Eşiği (ve üstü)",
        min_value=max(orta_esik + 5, 30),
        max_value=70,
        value=45,
        step=1,
    )

    st.divider()
    st.markdown(
        f"""
        **Puanlama Metodolojisi**
        * İlk 3 soru puanlama dışıdır.
        * **4 kritik klinik soru:** `2.0x` ağırlık
        * **4 derin izolasyon sorusu:** `1.5x` ağırlık
        * **6 kaçınma & kampüs sorusu:** `1.0x` ağırlık
        * **Maksimum Puan:** `{int(MAKS_PUAN)}`
        """
    )
    st.info("🔄 Veriler her **60 saniyede bir** Google E-Tablolar'dan otomatik güncellenir.")


st.title("📊 Öğrenci Yalnızlık & Psikolojik Destek Analizi")


@st.fragment(run_every=60)
def canli_panel(orta_esik, agir_esik):
    try:
        df = pd.read_csv(csv_linkine_cevir(SHEET_LINKI))
    except Exception as e:
        st.error(f"Veri çekilemedi. Tablonun paylaşım ayarını kontrol et: {e}")
        return

    df.columns = [c.strip() for c in df.columns]

    if df.shape[1] < 18:
        st.error("Tabloda beklenen soru sütunları bulunamadı.")
        return

    soru_sutunlari = df.columns[4:18]

    # Sadece gerçek yanıtları tut (boş satırları temizle)
    df = df[df.iloc[:, 0].notna() & (df.iloc[:, 0].astype(str).str.strip() != "")]
    df = df.dropna(subset=soru_sutunlari, how="all").reset_index(drop=True)

    if df.empty:
        st.info("Henüz anket yanıtı bulunmuyor.")
        return

    st.caption(
        f"🔄 Son güncelleme: **{datetime.now().strftime('%H:%M:%S')}**  |  "
        f"Aktif Eşikler: **Sağlıklı ≤ {orta_esik}** • **Orta Risk {orta_esik + 1}–{agir_esik - 1}** • **Ağır Destek ≥ {agir_esik}**"
    )

    # --- HESAPLAMALAR ---
    ham_puanlar = df[soru_sutunlari].apply(
        lambda col: col.astype(str).str.strip().map(PUAN_HARITASI)
    )
    agirlikli_puanlar = ham_puanlar.fillna(0).mul(SORU_AGIRLIKLARI, axis=1)

    sonuc_df = pd.DataFrame()
    sonuc_df["Öğrenci No"] = [f"Öğrenci #{i + 1}" for i in range(len(df))]
    sonuc_df["Zaman Damgası"] = df.iloc[:, 0].astype(str).str.strip()
    sonuc_df["Tarih"] = pd.to_datetime(
        sonuc_df["Zaman Damgası"], dayfirst=True, errors="coerce"
    )
    sonuc_df["Toplam Puan"] = agirlikli_puanlar.sum(axis=1).round(1)
    sonuc_df["Durum"] = sonuc_df["Toplam Puan"].apply(
        lambda p: durum_belirle(p, orta_esik, agir_esik)
    )

    # Sosyal bağlam sütunları (T, U, V)
    if df.shape[1] > 21:
        sonuc_df["Görüşme Sıklığı"] = df.iloc[:, 19].astype(str).str.strip()
        sonuc_df["Kulüp / STK"] = df.iloc[:, 20].astype(str).str.strip()
        sonuc_df["Arkadaş Sayısı"] = df.iloc[:, 21].astype(str).str.strip()

    # --- ÜST KPI KARTLARI ---
    toplam = len(sonuc_df)
    agir_sayi = int((sonuc_df["Durum"] == "Ağır Psikolojik Desteğe Muhtaç").sum())
    orta_sayi = int((sonuc_df["Durum"] == "Psikolojik Desteğe İhtiyacı Olabilir").sum())
    saglikli_sayi = int((sonuc_df["Durum"] == "Sağlıklı").sum())
    ort_puan = sonuc_df["Toplam Puan"].mean()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("👥 Toplam Katılımcı", f"{toplam}")
    c2.metric("🔴 Ağır Destek", f"{agir_sayi}", f"%{agir_sayi / toplam * 100:.1f}")
    c3.metric("🟡 Destek Gerekebilir", f"{orta_sayi}", f"%{orta_sayi / toplam * 100:.1f}")
    c4.metric("🟢 Sağlıklı", f"{saglikli_sayi}", f"%{saglikli_sayi / toplam * 100:.1f}")
    c5.metric("📌 Ortalama Puan", f"{ort_puan:.1f} / {int(MAKS_PUAN)}")

    st.write("")

    # --- 4 SEKMELİ PROFESYONEL YAPI ---
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Genel Bakış",
        "🔍 Soru & Boyut Analizi",
        "🤝 Sosyal Yaşam İlişkisi",
        "⏱️ Zaman Akışı & Veri Tablosu",
    ])

    # ==========================================
    # TAB 1: GENEL BAKIŞ
    # ==========================================
    with tab1:
        dagilim = (
            sonuc_df["Durum"]
            .value_counts()
            .reindex(SIRALI_DURUMLAR, fill_value=0)
            .reset_index()
        )
        dagilim.columns = ["Durum", "Öğrenci Sayısı"]
        dagilim["Oran (%)"] = (dagilim["Öğrenci Sayısı"] / toplam * 100).round(1)

        col_sol, col_sag = st.columns([1.05, 1.35])

        with col_sol:
            st.subheader("Risk Grubu Oranları")
            fig_donut = px.pie(
                dagilim,
                names="Durum",
                values="Öğrenci Sayısı",
                hole=0.52,
                color="Durum",
                color_discrete_map=RENK_HARITASI,
            )
            fig_donut.update_traces(
                textposition="inside",
                textinfo="percent+value",
                hovertemplate="<b>%{label}</b><br>Öğrenci: %{value}<br>Oran: %{percent}<extra></extra>",
            )
            fig_donut.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
                margin=dict(t=20, b=40, l=10, r=10),
                annotations=[
                    dict(
                        text=f"<b>{toplam}</b><br>Öğrenci",
                        x=0.5,
                        y=0.5,
                        font_size=18,
                        showarrow=False,
                    )
                ],
            )
            st.plotly_chart(fig_donut, use_container_width=True, key="chart_donut")

        with col_sag:
            st.subheader("Puan Dağılımı ve Kritik Eşikler")
            fig_hist = px.histogram(
                sonuc_df,
                x="Toplam Puan",
                color="Durum",
                nbins=24,
                color_discrete_map=RENK_HARITASI,
                category_orders={"Durum": SIRALI_DURUMLAR},
                opacity=0.88,
            )
            fig_hist.add_vline(
                x=orta_esik,
                line_dash="dash",
                line_color="#F4A261",
                annotation_text=f"Orta Risk ({orta_esik})",
                annotation_position="top left",
            )
            fig_hist.add_vline(
                x=agir_esik,
                line_dash="dash",
                line_color="#E63946",
                annotation_text=f"Ağır Destek ({agir_esik})",
                annotation_position="top right",
            )
            fig_hist.update_layout(
                xaxis_title="Ağırlıklı Toplam Puan (0–80)",
                yaxis_title="Öğrenci Sayısı",
                bargap=0.08,
                legend_title="",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(t=40, b=20, l=10, r=10),
            )
            st.plotly_chart(fig_hist, use_container_width=True, key="chart_hist")

        st.subheader("Durum Bazlı Öğrenci Sayıları")
        fig_bar = px.bar(
            dagilim,
            x="Durum",
            y="Öğrenci Sayısı",
            color="Durum",
            text=dagilim.apply(lambda r: f"{r['Öğrenci Sayısı']} (%{r['Oran (%)']})", axis=1),
            color_discrete_map=RENK_HARITASI,
        )
        fig_bar.update_layout(
            showlegend=False,
            xaxis_title="",
            yaxis_title="Kişi Sayısı",
            margin=dict(t=20, b=10, l=10, r=10),
        )
        fig_bar.update_traces(textposition="outside")
        st.plotly_chart(fig_bar, use_container_width=True, key="chart_bar")

    # ==========================================
    # TAB 2: SORU & BOYUT ANALİZİ
    # ==========================================
    with tab2:
        # 4 psikolojik boyut için 0–100 normalize risk indeksi
        boyut_satirlari = []
        for boyut_adi in dict.fromkeys(m["boyut"] for m in SORU_META):
            indeksler = [i for i, m in enumerate(SORU_META) if m["boyut"] == boyut_adi]
            boyut_maks = sum(SORU_META[i]["agirlik"] * 4 for i in indeksler)
            boyut_ort = agirlikli_puanlar.iloc[:, indeksler].sum(axis=1).mean()
            indeks_100 = (boyut_ort / boyut_maks) * 100
            boyut_satirlari.append({"Boyut": boyut_adi, "Risk İndeksi (0-100)": round(indeks_100, 1)})
        boyut_df = pd.DataFrame(boyut_satirlari)

        # Soru bazlı ortalama şiddet & "Sık Sık / Her Zaman" oranı
        soru_ozet = []
        for i, meta in enumerate(SORU_META):
            seri = ham_puanlar.iloc[:, i]
            yuksek_oran = (seri >= 3).mean() * 100
            soru_ozet.append({
                "Soru": meta["kisa"],
                "Boyut": meta["boyut"],
                "Ağırlık": f"{meta['agirlik']}x",
                "Ortalama (0-4)": round(seri.mean(), 2),
                "Sık/Her Zaman (%)": round(yuksek_oran, 1),
            })
        soru_ozet_df = pd.DataFrame(soru_ozet).sort_values("Sık/Her Zaman (%)", ascending=True)

        c_radar, c_soru = st.columns([1, 1.35])

        with c_radar:
            st.subheader("Psikolojik Boyut Profili (0–100)")
            kategoriler = boyut_df["Boyut"].tolist()
            degerler = boyut_df["Risk İndeksi (0-100)"].tolist()
            fig_radar = go.Figure(
                data=go.Scatterpolar(
                    r=degerler + [degerler[0]],
                    theta=kategoriler + [kategoriler[0]],
                    fill="toself",
                    fillcolor="rgba(230, 57, 70, 0.22)",
                    line=dict(color="#E63946", width=2.5),
                    marker=dict(size=7),
                )
            )
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                showlegend=False,
                margin=dict(t=35, b=35, l=45, r=45),
            )
            st.plotly_chart(fig_radar, use_container_width=True, key="chart_radar")
            st.caption("Her boyut kendi maksimum puanına oranlanarak 0–100 arası normalize edilmiştir.")

        with c_soru:
            st.subheader("En Yaygın Belirtiler ('Sık Sık' veya 'Her Zaman' Oranı)")
            fig_top = px.bar(
                soru_ozet_df,
                x="Sık/Her Zaman (%)",
                y="Soru",
                orientation="h",
                color="Ağırlık",
                text=soru_ozet_df["Sık/Her Zaman (%)"].apply(lambda x: f"%{x:.1f}"),
                color_discrete_map={"2.0x": "#E63946", "1.5x": "#F4A261", "1.0x": "#457B9D"},
                hover_data=["Boyut", "Ortalama (0-4)"],
            )
            fig_top.update_layout(
                xaxis_title="Sık Sık / Her Zaman İşaretleyen Öğrenci Oranı (%)",
                yaxis_title="",
                legend_title="Soru Ağırlığı",
                height=480,
                margin=dict(t=20, b=20, l=10, r=20),
            )
            fig_top.update_traces(textposition="outside")
            st.plotly_chart(fig_top, use_container_width=True, key="chart_top_q")

        st.divider()
        st.subheader("Tüm Soruların Cevap Dağılımı (%100 Yığılmış Likert)")
        likert_verisi = []
        cevap_sirasi = ["Hiçbir Zaman", "Nadiren", "Bazen", "Sık Sık", "Her Zaman"]
        for i, meta in enumerate(SORU_META):
            temiz_col = df[soru_sutunlari[i]].astype(str).str.strip()
            oranlar = temiz_col.value_counts(normalize=True) * 100
            for secenek in cevap_sirasi:
                likert_verisi.append({
                    "Soru": meta["kisa"],
                    "Cevap": secenek,
                    "Oran (%)": round(oranlar.get(secenek, 0.0), 1),
                })
        likert_df = pd.DataFrame(likert_verisi)

        fig_likert = px.bar(
            likert_df,
            x="Oran (%)",
            y="Soru",
            color="Cevap",
            orientation="h",
            color_discrete_map=LIKERT_RENKLERI,
            category_orders={
                "Cevap": cevap_sirasi,
                "Soru": soru_ozet_df["Soru"].tolist(),
            },
        )
        fig_likert.update_layout(
            barmode="stack",
            xaxis=dict(range=[0, 100], title="Cevap Oranı (%)"),
            yaxis_title="",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            height=520,
            margin=dict(t=40, b=20, l=10, r=10),
        )
        st.plotly_chart(fig_likert, use_container_width=True, key="chart_likert")

    # ==========================================
    # TAB 3: SOSYAL YAŞAM & RİSK İLİŞKİSİ
    # ==========================================
    with tab3:
        if "Kulüp / STK" not in sonuc_df.columns:
            st.info("Sosyal yaşam sütunları tabloda bulunamadı.")
        else:
            st.caption(
                "Bu bölüm, kulüp katılımı ve arkadaşlık bağlarının psikolojik risk puanıyla nasıl ilişkili olduğunu gösterir."
            )

            # 1. Kulüp / STK Katılımı
            kulup_sira = sirali_kategoriler(
                sonuc_df["Kulüp / STK"],
                [
                    "Hayır hiçbirine üye değilim",
                    "Üyeyim ama etkinliklere gitmiyorum",
                    "Evet aktif katılıyorum",
                ],
            )
            arkadas_sira = sirali_kategoriler(
                sonuc_df["Arkadaş Sayısı"],
                ["Hiç yok", "1-2 kişi", "3-5 kişi", "5'ten fazla"],
            )
            gorusme_sira = sirali_kategoriler(
                sonuc_df["Görüşme Sıklığı"],
                ["Çok nadir/Hiç", "Ayda bir", "Haftada 1-2 kez", "Neredeyse her gün"],
            )

            s_col1, s_col2 = st.columns(2)

            with s_col1:
                st.subheader("Kulüp / STK Katılımına Göre Risk Puanı")
                kulup_df = sonuc_df[sonuc_df["Kulüp / STK"].isin(kulup_sira)]
                fig_kulup = px.box(
                    kulup_df,
                    x="Kulüp / STK",
                    y="Toplam Puan",
                    color="Kulüp / STK",
                    category_orders={"Kulüp / STK": kulup_sira},
                    points="outliers",
                )
                fig_kulup.add_hline(y=agir_esik, line_dash="dot", line_color="#E63946")
                fig_kulup.add_hline(y=orta_esik, line_dash="dot", line_color="#F4A261")
                fig_kulup.update_layout(
                    showlegend=False,
                    xaxis_title="",
                    yaxis_title="Toplam Risk Puanı",
                    margin=dict(t=20, b=20, l=10, r=10),
                )
                st.plotly_chart(fig_kulup, use_container_width=True, key="chart_kulup")

            with s_col2:
                st.subheader("Sık Görüşülen Arkadaş Sayısına Göre Risk Puanı")
                ark_df = sonuc_df[sonuc_df["Arkadaş Sayısı"].isin(arkadas_sira)]
                fig_ark = px.box(
                    ark_df,
                    x="Arkadaş Sayısı",
                    y="Toplam Puan",
                    color="Arkadaş Sayısı",
                    category_orders={"Arkadaş Sayısı": arkadas_sira},
                    points="outliers",
                )
                fig_ark.add_hline(y=agir_esik, line_dash="dot", line_color="#E63946")
                fig_ark.add_hline(y=orta_esik, line_dash="dot", line_color="#F4A261")
                fig_ark.update_layout(
                    showlegend=False,
                    xaxis_title="",
                    yaxis_title="Toplam Risk Puanı",
                    margin=dict(t=20, b=20, l=10, r=10),
                )
                st.plotly_chart(fig_ark, use_container_width=True, key="chart_ark")

            st.divider()
            st.subheader("Yüz Yüze Görüşme Sıklığına Göre Risk Grubu Dağılımı")
            gor_df = sonuc_df[sonuc_df["Görüşme Sıklığı"].isin(gorusme_sira)]
            capraz = (
                gor_df.groupby(["Görüşme Sıklığı", "Durum"])
                .size()
                .reset_index(name="Öğrenci Sayısı")
            )
            fig_gor = px.bar(
                capraz,
                x="Görüşme Sıklığı",
                y="Öğrenci Sayısı",
                color="Durum",
                barmode="group",
                color_discrete_map=RENK_HARITASI,
                category_orders={
                    "Görüşme Sıklığı": gorusme_sira,
                    "Durum": SIRALI_DURUMLAR,
                },
                text="Öğrenci Sayısı",
            )
            fig_gor.update_layout(
                xaxis_title="En Yakın Arkadaşlarla Yüz Yüze Görüşme Sıklığı",
                yaxis_title="Öğrenci Sayısı",
                legend_title="",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            )
            fig_gor.update_traces(textposition="outside")
            st.plotly_chart(fig_gor, use_container_width=True, key="chart_gorusme")

    # ==========================================
    # TAB 4: ZAMAN AKIŞI & VERİ TABLOSU
    # ==========================================
    with tab4:
        gecerli_tarih = sonuc_df.dropna(subset=["Tarih"]).sort_values("Tarih")
        if not gecerli_tarih.empty:
            st.subheader("Zaman İçinde Anket Katılım Akışı")
            gunluk = (
                gecerli_tarih.assign(Gün=gecerli_tarih["Tarih"].dt.date)
                .groupby("Gün")
                .agg(
                    Yeni_Katılımcı=("Toplam Puan", "count"),
                    Ortalama_Puan=("Toplam Puan", "mean"),
                )
                .reset_index()
            )
            gunluk["Toplam Katılımcı"] = gunluk["Yeni_Katılımcı"].cumsum()

            fig_zaman = px.area(
                gunluk,
                x="Gün",
                y="Toplam Katılımcı",
                markers=True,
                hover_data={"Yeni_Katılımcı": True, "Ortalama_Puan": ":.1f"},
                color_discrete_sequence=["#264653"],
            )
            fig_zaman.update_layout(
                xaxis_title="Tarih",
                yaxis_title="Kümülatif Katılımcı Sayısı",
                margin=dict(t=20, b=20, l=10, r=10),
            )
            st.plotly_chart(fig_zaman, use_container_width=True, key="chart_zaman")

        st.divider()
        st.subheader("Detaylı Öğrenci Sonuç Tablosu")

        secili_durumlar = st.multiselect(
            "Duruma göre filtrele:",
            options=SIRALI_DURUMLAR,
            default=SIRALI_DURUMLAR,
            key="tablo_filtre",
        )

        gosterim_sutunlari = ["Öğrenci No", "Zaman Damgası", "Toplam Puan", "Durum"]
        for ek in ["Arkadaş Sayısı", "Görüşme Sıklığı", "Kulüp / STK"]:
            if ek in sonuc_df.columns:
                gosterim_sutunlari.append(ek)

        filtreli = (
            sonuc_df[sonuc_df["Durum"].isin(secili_durumlar)][gosterim_sutunlari]
            .sort_values(by="Toplam Puan", ascending=False)
        )

        st.dataframe(
            filtreli.style.apply(
                lambda col: [durum_rengi(v) for v in col], subset=["Durum"]
            ),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Toplam Puan": st.column_config.ProgressColumn(
                    "Toplam Puan",
                    min_value=0,
                    max_value=float(MAKS_PUAN),
                    format="%.1f / 80",
                )
            },
        )

        csv_cikti = filtreli.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "📥 Filtrelenmiş Raporu CSV (Excel) Olarak İndir",
            data=csv_cikti,
            file_name=f"ogrenci_destek_raporu_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            key="btn_csv_indir",
        )


canli_panel(orta_esik, agir_esik)