import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import time

# --- 日本語フォント対策 ---
try:
    import japanize_matplotlib
    sns.set_theme(style="whitegrid", font="IPAexGothic")
except ImportError:
    sns.set_theme(style="whitegrid")
    st.sidebar.warning("⚠️ `japanize-matplotlib` が見つかりません。日本語が文字化けする可能性があります。")

# ============================================================
# plt.close() をラップしたヘルパー
# ============================================================
def show_fig(fig):
    """st.pyplot() + plt.close() をセットで呼ぶ。メモリリーク防止。"""
    st.pyplot(fig)
    plt.close(fig)

# ============================================================
# データ生成関数
# global 宣言を除去。戻り値のみで共有する。
# ============================================================
@st.cache_data
def generate_data(n_groups, n_samples_per_group, group_variance, noise_variance, seed=42):
    np.random.seed(seed)
    global_intercept = 50.0
    global_slope = 3.5
    data = []
    actual_intercepts = {}
    field_names = [f'圃場_{chr(65 + i)}' for i in range(n_groups)]

    for field_name in field_names:
        field_effect = np.random.normal(0, np.sqrt(group_variance))
        actual_intercept = global_intercept + field_effect
        actual_intercepts[field_name] = actual_intercept
        X = np.random.uniform(5, 20, n_samples_per_group)
        noise = np.random.normal(0, np.sqrt(noise_variance), n_samples_per_group)
        Y = actual_intercept + global_slope * X + noise
        df = pd.DataFrame({
            '圃場': field_name,
            '肥料の投入量(kg)': X,
            '収穫量(kg)': Y
        })
        data.append(df)

    return pd.concat(data, ignore_index=True), actual_intercepts

# ============================================================
# UI 設定
# ============================================================
st.set_page_config(
    page_title="ベイジアン・アグリカルチャー",
    layout="wide",
    page_icon="🌾"
)

st.title("🌾 ベイジアン・アグリカルチャー：経験とデータを紡ぐ階層ベイズ")
st.markdown("""
**〜 頻度論の限界を超え、不確実性をコントロールする世界へようこそ 〜**

この研修アプリでは、農業データ（肥料と収穫量）を題材に、なぜ現代のデータサイエンスにおいて
「階層ベイズモデル」が最強の武器の1つと呼ばれているのか、その本質を体感します。
""")

st.sidebar.success(
    "🎉 **Welcome to Bayesian World!**\n\n"
    "タブ③では、GLMMからベイズへの移行が『計算方法が変わっただけ』\n"
    "であることを体験できます。"
)

# ============================================================
# 共通スライダーをサイドバーで一元管理
# タブ1・タブ2・タブ5 が同一パラメータを参照できるようにする
# ============================================================
st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ 共通データ設定")
n_groups   = st.sidebar.slider("圃場（畑）の数",           2,   8,  4, key="sb_groups")
n_samples  = st.sidebar.slider("1圃場あたりのデータ数",   5,  50, 15, key="sb_samples")
group_var  = st.sidebar.slider("圃場間の土壌のばらつき",  0.0, 200.0, 80.0, key="sb_gvar")
noise_var  = st.sidebar.slider("天候などのノイズ",        10.0, 100.0, 30.0, key="sb_nvar")

# キャッシュ済みデータ（全タブ共通）
df, actual_intercepts = generate_data(n_groups, n_samples, group_var, noise_var)

# ============================================================
# タブ作成
# ============================================================
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "① ☕【コラム】ベイズ復権の歴史",
    "② 実務でのメリット",
    "③ 💻 Rでの分析疑似体験",
    "④ プーリングの違い",
    "⑤ 不確実性の評価",
    "⑥ 縮小推定 (計算の安定)",
])

# ============================================================
# タブ1：ベイズの歴史（コラム）
# ============================================================
with tab1:
    st.header("☕ 異端から主役へ。ベイズ統計の波乱万丈な250年")
    st.markdown("""
    現在でこそAIやデータサイエンスの強力な武器として輝いているベイズ推定ですが、
    20世紀のほとんどの期間、**「非科学的だ」として学会から徹底的に迫害されていた**
    過去を持っています。
    """)
    st.markdown("---")

    st.subheader("📜 1. 誕生と洗練（18世紀）")
    st.markdown("""
    物語は1700年代、イギリスの**トーマス・ベイズ牧師**が残した1冊のノートから始まります。
    「結果から原因の確率を逆算する」という画期的なアイデアでしたが、彼はそれを発表することなくこの世を去りました。
    没後、友人の**リチャード・プライス**が遺稿を整理して1763年に発表。
    その後、フランスの天才数学者**ピエール＝シモン・ラプラス**が1774年に独立して同様の定理を導き出し、
    現代につながる数学的な形式として完成させました。
    """)

    st.subheader("🌑 2. 迫害と冬の時代（1920年代〜）")
    st.markdown("""
    しかし20世紀初頭、現代統計学の父と呼ばれる**ロナルド・フィッシャー**（分散分析やp値の生みの親）が登場し、
    **「客観的なデータのみを信じるべきだ！人間の思い込みを入れるベイズ統計はオカルトだ！」**
    と猛烈に批判しました。彼の一声によりベイズ統計は学会から追放されます。
    """)

    st.subheader("🕵️‍♂️ 3. アングラでの活躍と極秘任務（第二次世界大戦〜冷戦）")
    st.markdown("""
    表舞台から姿を消したベイズですが、実務の最前線では秘密裏に大活躍していました。

    - **エニグマ暗号の解読**：**アラン・チューリング**は、「前の解読結果」を元に「次の候補」を
      絞り込むベイズ的な推論アプローチ（バンバリスムス法）を暗号解読に応用しました。
      この功績が連合国の情報戦に大きく貢献したことは広く認められています。
    - **行方不明の潜水艦探索**：冷戦時代、米軍はベイズ更新で沈没潜水艦を発見しました。

    **「ベイズは実際に機能する。だが、学会では絶対に口にしてはいけない」**――これが当時の合言葉でした。
    """)

    st.subheader("💻 4. 救世主『MCMC』とパソコンの登場（1990年代）")
    st.markdown("""
    ベイズが敬遠されたもう一つの致命的な理由は、
    **「計算が人間業では不可能なほど複雑すぎた（多重積分が解けない）」** ことでした。

    しかし1990年代、圧倒的な計算力を持つパソコンの普及と、
    原爆開発（マンハッタン計画）から生まれた**MCMC（マルコフ連鎖モンテカルロ法）**の再発見により、
    不可能だったベイズ計算が一瞬で終わるようになりました。
    """)

    st.subheader("🤖 5. 現代AIの「コア技術」として（現在）")
    st.markdown("""
    - **自動運転**：センサーのノイズや歩行者の飛び出し確率という不確実性を瞬時に計算
    - **生成AI**：複雑な言語モデルの学習における不確実性の最適化
    - **ビジネス意思決定**：メガベンチャーが日々行うA/Bテスト

    かつて「主観的だ」と批判された「人間の経験則（事前分布）」と「データ」の融合は、
    現代のAI開発において絶対に欠かせない主役へと返り咲いたのです。
    """)

# ============================================================
# タブ2：実務でのメリット
# ============================================================
with tab2:
    st.header("2. 実務の現場でベイズ推定が選ばれる理由")
    st.markdown("""
    頻度論（OLS・GLM）が「データさえあれば答えを出せる」手法だとすると、
    ベイズは **「不完全なデータからでも、不確実性を正直に示しながら答えを出せる」** 手法です。
    現場で起きる「困った」に一番寄り添えるのがベイズの強みです。
    """)

    st.markdown("---")

    # ============================================================
    # メリット6枚カード（2列×3行）
    # ============================================================
    st.subheader("💡 6つの実務メリット")

    card_data = [
        {
            "icon": "📢",
            "title": "1. 直感的な確率の解釈",
            "body": (
                "頻度論の信頼区間は「同じ実験を100回繰り返したときに真値を含む割合」という\n"
                "回りくどい解釈が必要です。\n\n"
                "ベイズの**信用区間**は「この範囲に真値がある確率が95%」と直接言えます。\n"
                "「この品種で増収する確率は82%」のように、意思決定者に伝わる言葉で話せます。"
            ),
        },
        {
            "icon": "🩹",
            "title": "2. 欠損・不完全データへの強さ",
            "body": (
                "台風・機器故障・記録漏れで**データが途中から消えても**、\n"
                "ベイズは事前分布と残りのデータを組み合わせて推定を継続できます。\n\n"
                "OLSはリストワイズ除去（欠損行を全削除）しか選択肢がなく、\n"
                "サンプルが激減して推定が不安定になりがちです。"
            ),
        },
        {
            "icon": "📋",
            "title": "3. アンケート・少数回答データ",
            "body": (
                "「新品種の食味アンケート：回収10件、5段階評価」のような\n"
                "**少数・順序尺度データ**は、OLSでは仮定が崩れて信頼できません。\n\n"
                "ベイズなら過去の類似品種の知見を**事前分布**として組み込むことで、\n"
                "少ないサンプルでも崩れない推定が可能です。\n"
                "消費者パネル調査・職員満足度調査でも同様に有効です。"
            ),
        },
        {
            "icon": "🧩",
            "title": "4. ゼロ過剰・複雑な分布",
            "body": (
                "「病害虫の発生数」は発生ゼロが大多数で、発生すると急増する\n"
                "**ゼロ過剰データ**になりがちです。\n\n"
                "通常のポアソン回帰では対応困難ですが、ベイズなら\n"
                "Zero-Inflated Poissonモデルを同じ`brm()`文法でそのまま指定でき、\n"
                "「隣の圃場は土が似ている」といった**空間的な相関**も自由に組み込めます。"
            ),
        },
        {
            "icon": "🔄",
            "title": "5. 逐次更新（データが増えるたびに学習）",
            "body": (
                "ベイズの最大の特徴は**「今日の事後分布が、明日の事前分布になる」**点です。\n\n"
                "春の調査結果 → 夏の施肥試験 → 秋の収量データ、と\n"
                "情報が積み重なるにつれて推定が自動的に精度を上げていきます。\n"
                "病害予察・リアルタイム気象補正など、**継続観測データ**に最適です。"
            ),
        },
        {
            "icon": "⚖️",
            "title": "6. 専門家の経験則を数値化できる",
            "body": (
                "「この圃場は例年、収量が平均より10%高い」という\n"
                "ベテランの経験則を**事前分布**という形で数式に組み込めます。\n\n"
                "OLSは「データだけが真実」という立場ですが、\n"
                "農業のように長年の経験知が蓄積された分野では、\n"
                "その知識を活かせるベイズの方が現実に即した推定になります。"
            ),
        },
    ]

    for row_start in range(0, 6, 2):
        col_a, col_b = st.columns(2)
        for col, idx in zip([col_a, col_b], [row_start, row_start + 1]):
            card = card_data[idx]
            with col:
                st.markdown(f"#### {card['icon']} {card['title']}")
                st.info(card["body"])

    st.markdown("---")

    # ============================================================
    # 【図解】不完全データでの推定力比較（インタラクティブ）
    # ============================================================
    st.subheader("🔬 体験：不完全データでの推定力を比較する")
    st.markdown("""
    アンケートや圃場調査でよくある「**回収率が低い・途中でデータが消える**」状況を再現します。
    欠損率を変えて、OLSとベイズがどう違う振る舞いをするか確認してください。
    """)

    col_sl1, col_sl2 = st.columns([1, 2])
    with col_sl1:
        missing_pct = st.slider(
            "欠損率（データが消える割合）", 0, 80, 30, step=10,
            key="t2_missing", format="%d%%"
        )
        n_total = 30
        prior_mean  = st.slider("事前知識：平均収量 (kg)", 60, 120, 85, key="t2_prior_mean")
        prior_strength_t2 = st.slider("事前知識の強さ（仮想サンプル数）", 1, 20, 5, key="t2_prior_str")

    # データ生成
    np.random.seed(42)
    true_mean = 88.0
    true_sd   = 12.0
    all_data  = np.random.normal(true_mean, true_sd, n_total)
    n_missing = int(n_total * missing_pct / 100)
    obs_idx   = np.random.choice(n_total, n_total - n_missing, replace=False)
    observed  = all_data[obs_idx]
    n_obs     = len(observed)

    # OLS推定（標本平均・標本SE）
    if n_obs >= 2:
        ols_mean = observed.mean()
        ols_se   = observed.std(ddof=1) / np.sqrt(n_obs)
        ols_ci   = (ols_mean - 1.96 * ols_se, ols_mean + 1.96 * ols_se)
    else:
        ols_mean, ols_se = np.nan, np.nan
        ols_ci = (np.nan, np.nan)

    # ベイズ推定（正規-正規共役モデル）
    # 事後平均 = 加重平均（事前 vs 観測）
    bayes_weight  = n_obs / (n_obs + prior_strength_t2)
    bayes_mean    = bayes_weight * (observed.mean() if n_obs > 0 else prior_mean) \
                    + (1 - bayes_weight) * prior_mean
    bayes_var_post = true_sd**2 / (n_obs + prior_strength_t2 + 1e-9)
    bayes_sd_post  = np.sqrt(bayes_var_post)
    bayes_ci       = (bayes_mean - 1.96 * bayes_sd_post,
                      bayes_mean + 1.96 * bayes_sd_post)

    with col_sl2:
        fig_miss, ax_miss = plt.subplots(figsize=(7, 4))
        ax_miss.set_facecolor('#FEFEFE')

        x_range = np.linspace(40, 140, 300)

        # 真の分布（薄いグレー）
        ax_miss.fill_between(
            x_range,
            np.exp(-0.5 * ((x_range - true_mean) / true_sd) ** 2),
            alpha=0.10, color='gray', label=f'真の分布（μ={true_mean}）'
        )
        ax_miss.axvline(true_mean, color='gray', lw=1.5, ls=':', alpha=0.6)

        # OLS推定分布
        if n_obs >= 2:
            ols_curve = np.exp(-0.5 * ((x_range - ols_mean) / (ols_se * 3 + 1e-9)) ** 2)
            ax_miss.plot(x_range, ols_curve, color='#E07B54', lw=2,
                         label=f'OLS推定（平均={ols_mean:.1f}, n={n_obs}）')
            ax_miss.axvline(ols_mean, color='#E07B54', lw=1.5, ls='--', alpha=0.7)
        else:
            ax_miss.text(0.5, 0.5, 'データ不足：\nOLS推定不可',
                         transform=ax_miss.transAxes, ha='center',
                         fontsize=11, color='#E07B54')

        # ベイズ事後分布
        bayes_curve = np.exp(-0.5 * ((x_range - bayes_mean) / (bayes_sd_post * 3 + 1e-9)) ** 2)
        ax_miss.plot(x_range, bayes_curve, color='#5BAD72', lw=2,
                     label=f'ベイズ事後分布（平均={bayes_mean:.1f}）')
        ax_miss.axvline(bayes_mean, color='#5BAD72', lw=1.5, ls='--', alpha=0.7)

        # 事前分布（細い点線）
        prior_curve = np.exp(-0.5 * ((x_range - prior_mean) / (true_sd * 1.5)) ** 2) * 0.6
        ax_miss.plot(x_range, prior_curve, color='#4A90D9', lw=1.2, ls=':',
                     alpha=0.7, label=f'事前分布（μ={prior_mean}）')

        ax_miss.set_xlabel('収量推定値 (kg)', fontsize=9)
        ax_miss.set_ylabel('相対確率', fontsize=9)
        ax_miss.set_title(
            f"欠損率 {missing_pct}%  ／  観測数 {n_obs}/{n_total}件",
            fontsize=10, fontweight='bold'
        )
        ax_miss.legend(fontsize=8, loc='upper left')
        for spine in ax_miss.spines.values():
            spine.set_edgecolor('#CCCCCC')
        show_fig(fig_miss)

    # 結果サマリー
    r1, r2, r3 = st.columns(3)
    with r1:
        st.metric("観測できたデータ数", f"{n_obs} / {n_total} 件",
                  delta=f"欠損 {n_missing} 件", delta_color="inverse")
    with r2:
        if n_obs >= 2:
            st.metric("OLS推定（標本平均）", f"{ols_mean:.1f} kg",
                      delta=f"95%CI幅: {ols_ci[1]-ols_ci[0]:.1f} kg", delta_color="off")
        else:
            st.metric("OLS推定", "推定不可", delta="データ不足")
    with r3:
        st.metric("ベイズ推定（事後平均）", f"{bayes_mean:.1f} kg",
                  delta=f"95%信用区間幅: {bayes_ci[1]-bayes_ci[0]:.1f} kg", delta_color="off")

    st.caption(
        "⚠️ 簡略化モデル（正規-正規共役）による教育目的のシミュレーションです。"
        "実際のベイズ推定はMCMCで行います。"
    )

# ============================================================
# タブ3：Rでの分析疑似体験
# ============================================================
with tab3:
    st.header("3. Rで階層ベイズ：確率分布を切り替えてみよう")

    # ============================================================
    # 【図解】3手法の推定アプローチ比較
    # ============================================================
    st.subheader("📐 統計モデルの進化：3つの推定アプローチ")
    st.markdown("同じデータ・同じ数式でも、**「どうやってパラメータを求めるか」**が根本的に異なります。")

    np.random.seed(7)
    _x = np.array([5, 8, 10, 12, 15, 17, 20])
    _y = 50 + 3.5 * _x + np.random.normal(0, 7, len(_x))
    _x_line = np.linspace(4, 21, 100)

    fig_comp, axes = plt.subplots(1, 3, figsize=(14, 5))
    fig_comp.patch.set_facecolor('#F8F9FA')

    METHOD_COLORS = ['#E07B54', '#4A90D9', '#5BAD72']
    titles   = ["① 分散分析・線形回帰\n最小二乗法 (OLS)", "② GLM\n最尤推定法 (MLE)", "③ 階層ベイズ\nMCMC法"]
    subtitles = [
        "残差の二乗和を最小にする\n「1点」を解析的に一発計算",
        "データが得られる確率を\n最大にする「1点」を数値探索",
        "確率の「山（分布）」を\nサンプリングで力技で構築"
    ]

    # --- パネル① OLS ---
    ax = axes[0]
    ax.set_facecolor('#FEFEFE')
    _y_ols = 50 + 3.5 * _x_line
    ax.scatter(_x, _y, color=METHOD_COLORS[0], s=60, zorder=5, label='観測データ')
    ax.plot(_x_line, _y_ols, color=METHOD_COLORS[0], lw=2.5, label='OLS回帰直線')
    # 残差を描画
    for xi, yi in zip(_x, _y):
        y_hat = 50 + 3.5 * xi
        ax.plot([xi, xi], [yi, y_hat], color='gray', lw=1, ls='--', alpha=0.7)
    # 推定値を星マークで強調
    ax.scatter([12], [50 + 3.5 * 12], color=METHOD_COLORS[0], s=200,
               marker='*', zorder=6, label='推定値（1点）')
    ax.set_xlim(3, 22); ax.set_ylim(50, 130)
    ax.set_xlabel('肥料の投入量 (kg)', fontsize=9)
    ax.set_ylabel('収穫量 (kg)', fontsize=9)
    ax.set_title(titles[0], fontsize=10, fontweight='bold', color=METHOD_COLORS[0], pad=10)
    ax.text(0.5, -0.22, subtitles[0], transform=ax.transAxes,
            fontsize=8, ha='center', color='#555555', linespacing=1.6)
    # 残差注記
    ax.annotate('残差²の合計\nを最小化', xy=(15, 50 + 3.5*15), xytext=(17, 75),
                fontsize=7.5, color='gray',
                arrowprops=dict(arrowstyle='->', color='gray', lw=1))
    ax.legend(fontsize=7, loc='upper left')

    # --- パネル② MLE ---
    ax = axes[1]
    ax.set_facecolor('#FEFEFE')
    _y_mle = 50 + 3.5 * _x_line
    ax.scatter(_x, _y, color=METHOD_COLORS[1], s=60, zorder=5)
    ax.plot(_x_line, _y_mle, color=METHOD_COLORS[1], lw=2.5, label='MLE回帰直線')
    # 尤度を正規分布の「釣鐘」で表現
    for xi, yi in zip(_x[::2], _y[::2]):
        y_hat = 50 + 3.5 * xi
        _yd = np.linspace(y_hat - 20, y_hat + 20, 60)
        _prob = np.exp(-0.5 * ((_yd - y_hat) / 7) ** 2) * 4
        ax.fill_betweenx(_yd, xi, xi + _prob,
                         color=METHOD_COLORS[1], alpha=0.18)
    ax.scatter([12], [50 + 3.5 * 12], color=METHOD_COLORS[1], s=200,
               marker='*', zorder=6, label='推定値（1点）')
    ax.set_xlim(3, 22); ax.set_ylim(50, 130)
    ax.set_xlabel('肥料の投入量 (kg)', fontsize=9)
    ax.set_title(titles[1], fontsize=10, fontweight='bold', color=METHOD_COLORS[1], pad=10)
    ax.text(0.5, -0.22, subtitles[1], transform=ax.transAxes,
            fontsize=8, ha='center', color='#555555', linespacing=1.6)
    ax.annotate('各点の尤度\n（釣鐘の高さ）\nの積を最大化', xy=(17, 50 + 3.5*17),
                xytext=(18.5, 72), fontsize=7.5, color=METHOD_COLORS[1],
                arrowprops=dict(arrowstyle='->', color=METHOD_COLORS[1], lw=1))
    ax.legend(fontsize=7, loc='upper left')

    # --- パネル③ MCMC ---
    ax = axes[2]
    ax.set_facecolor('#FEFEFE')
    _y_bay = 50 + 3.5 * _x_line
    _band  = 12.0
    ax.scatter(_x, _y, color=METHOD_COLORS[2], s=60, zorder=5)
    ax.plot(_x_line, _y_bay, color=METHOD_COLORS[2], lw=2.5, label='事後平均（予測）')
    ax.fill_between(_x_line, _y_bay - _band, _y_bay + _band,
                    color=METHOD_COLORS[2], alpha=0.18, label='95% 信用区間')
    ax.fill_between(_x_line, _y_bay - _band*0.5, _y_bay + _band*0.5,
                    color=METHOD_COLORS[2], alpha=0.18)
    # MCMCサンプル軌跡のイメージ（細線を数本）
    np.random.seed(3)
    for _ in range(6):
        _a = np.random.normal(50, 4)
        _b = np.random.normal(3.5, 0.3)
        ax.plot(_x_line, _a + _b * _x_line,
                color=METHOD_COLORS[2], lw=0.6, alpha=0.35)
    ax.set_xlim(3, 22); ax.set_ylim(50, 130)
    ax.set_xlabel('肥料の投入量 (kg)', fontsize=9)
    ax.set_title(titles[2], fontsize=10, fontweight='bold', color=METHOD_COLORS[2], pad=10)
    ax.text(0.5, -0.22, subtitles[2], transform=ax.transAxes,
            fontsize=8, ha='center', color='#555555', linespacing=1.6)
    ax.annotate('「幅（不確実性）」\nが自動で得られる', xy=(14, _y_bay[np.argmin(np.abs(_x_line-14))] + _band),
                xytext=(16, 118), fontsize=7.5, color=METHOD_COLORS[2],
                arrowprops=dict(arrowstyle='->', color=METHOD_COLORS[2], lw=1))
    ax.legend(fontsize=7, loc='upper left')

    # 共通装飾：矢印と進化ラベル
    for i, ax in enumerate(axes):
        for spine in ax.spines.values():
            spine.set_edgecolor('#CCCCCC')
        ax.tick_params(labelsize=8)

    fig_comp.text(0.355, 0.94, '→', fontsize=22, ha='center', va='center',
                  color='#AAAAAA', fontweight='bold')
    fig_comp.text(0.645, 0.94, '→', fontsize=22, ha='center', va='center',
                  color='#AAAAAA', fontweight='bold')

    fig_comp.subplots_adjust(bottom=0.28, wspace=0.35)
    show_fig(fig_comp)

    # 比較表
    st.markdown("#### 🗂️ 3手法の比較まとめ")
    comparison_data = {
        "項目": ["Rの主な関数", "出力される答え", "不確実性の表現", "データが少ない場合", "複雑な階層構造", "計算速度"],
        "① OLS / ANOVA\n（最小二乗法）": ["lm() / aov()", "点推定（1つの値）", "信頼区間（頻度論的）", "△ 不安定になりやすい", "✕ 困難", "⚡ 最速"],
        "② GLM\n（最尤推定法）": ["glm() / glmer()", "点推定（1つの値）", "信頼区間（頻度論的）", "△ 不収束エラーあり", "△ lme4で対応可", "🔵 速い"],
        "③ 階層ベイズ\n（MCMC法）": ["brm() / stan()", "事後分布（確率の山）", "信用区間（直感的）", "◎ 事前分布で安定", "◎ 自然に組み込める", "🔴 遅い（分・時間単位）"],
    }
    st.dataframe(
        pd.DataFrame(comparison_data).set_index("項目"),
        use_container_width=True
    )

    st.markdown("---")
    st.markdown("""
    データの種類（連続値、0か1、カウント）に合わせてモデルを適切に選ぶことが最重要です。
    `brms` パッケージなら **`family = ...` の中身を書き換えるだけ**で
    全てのモデルを同じ文法で実行できます。
    """)

    model_choice = st.radio(
        "分析するモデル（確率分布）を切り替えてください：",
        [
            "① 正規回帰（連続データ：収穫量kgなど）",
            "② ロジスティック回帰（0か1データ：病害虫の発生有無など）",
            "③ ポアソン回帰（カウントデータ：1株あたりの果実の個数など）"
        ],
        horizontal=True
    )

    # モデル別メタ情報（各モデルで完全に独立したパラメータ定義）
    if "正規回帰" in model_choice:
        f_name      = "gaussian()"
        y_label     = "収穫量(kg)"
        x_label     = "肥料の投入量"
        link_name   = "identity"
        curve_desc  = "【直線モデル】肥料の量に対して、収穫量が直線的に変化すると仮定します。"
        est_intercept = 50.0
        est_slope     = 3.5
        est_sd        = float(np.sqrt(group_var))
        sigma_val     = float(np.sqrt(noise_var))
        family_param  = (
            f"sigma     {sigma_val:.2f}      0.28     "
            f"{max(0.1, sigma_val - 0.5):.2f}     {sigma_val + 0.5:.2f} 1.00"
        )

    elif "ロジスティック回帰" in model_choice:
        f_name      = "bernoulli()"
        y_label     = "健全度（0:発病, 1:健全）"
        x_label     = "防除（農薬散布）回数"
        link_name   = "logit"
        curve_desc  = "【S字カーブ】確率は必ず0〜1（0%〜100%）の間に収まります。"
        est_intercept = -2.2
        est_slope     = 0.45
        est_sd        = 0.60
        family_param  = "# (bernoulli分布では sigma パラメータは不要です)"

    else:  # ポアソン回帰
        f_name      = "poisson()"
        y_label     = "1株あたりの着果数(個)"
        x_label     = "日照時間(時間)"
        link_name   = "log"
        curve_desc  = "【指数カーブ】個数データはマイナスにならず、条件が良いと増加します。"
        est_intercept = 0.8
        est_slope     = 0.18
        est_sd        = 0.35
        family_param  = "# (poisson分布では平均=分散が仮定されるため sigma パラメータはありません)"

    # Rコード表示
    st.markdown("### 💻 実行するRスクリプト")
    r_code = f"""library(brms)

# family の中身だけが変わります。それ以外の構文は全て同一です。
bayes_model <- brm(
  formula = {y_label} ~ {x_label} + (1 | 圃場),
  data    = field_data,
  family  = {f_name}
)

summary(bayes_model)
conditional_effects(bayes_model)
"""
    st.code(r_code, language="R")

    st.markdown("---")
    st.subheader("🚀 R環境シミュレーター")

    # ボタン状態を session_state で保持（モデルが切り替わったらリセット）
    if "mcmc_model" not in st.session_state:
        st.session_state["mcmc_model"] = None

    if st.button(f"{f_name} で MCMC サンプリングを開始する", type="primary"):
        with st.spinner(f"⏳ RからStanを呼び出しています... {f_name} の計算を実行中..."):
            time.sleep(1.2)
        st.session_state["mcmc_model"] = model_choice

    # モデルが一致している場合のみ結果を表示
    if st.session_state.get("mcmc_model") == model_choice:
        st.success("✨ 分析が完了しました！実際に出力される結果を確認してください。")

        # summary 出力
        st.markdown(f"### 📊 ① `summary(bayes_model)` の出力（リンク関数: `{link_name}`）")
        summary_output = f"""\
 Family: {f_name.replace('()', '')}
 Links: mu = {link_name}
Formula: {y_label} ~ {x_label} + (1 | 圃場)
 Data: field_data (Number of observations: {len(df)})

Group-Level Effects:
~圃場 (Number of groups: {n_groups})
              Estimate Est.Error l-95% CI u-95% CI Rhat Bulk_ESS Tail_ESS
sd(Intercept)    {est_sd:.2f}      0.18     {max(0.01, est_sd - 0.30):.2f}    {est_sd + 0.40:.2f} 1.00     1450     1620

Population-Level Effects:
            Estimate Est.Error l-95% CI u-95% CI Rhat Bulk_ESS Tail_ESS
Intercept      {est_intercept:.2f}      0.25    {est_intercept - 0.50:.2f}    {est_intercept + 0.50:.2f} 1.00     1200     1450
{x_label:<20s}  {est_slope:.2f}      0.04     {est_slope - 0.08:.2f}     {est_slope + 0.08:.2f} 1.00     2500     2100

Family Specific Parameters:
{family_param}

Samples were drawn using sampling(NUTS).
✅ MCMC計算は正常に収束しました (All Rhat = 1.00).
"""
        st.code(summary_output, language="text")

        # conditional_effects グラフ
        st.markdown(f"### 📈 ② `conditional_effects(bayes_model)` の描画結果")
        st.caption(curve_desc)

        fig_cond, ax_cond = plt.subplots(figsize=(8, 4))

        if "正規回帰" in model_choice:
            x_line = np.linspace(5, 20, 100)
            y_line = est_intercept + est_slope * x_line
            band   = (np.sqrt(noise_var) / np.sqrt(n_samples)) * 1.96 + 0.5
            ax_cond.plot(x_line, y_line, color='#1f77b4', linewidth=2.5, label='予測の平均関係')
            ax_cond.fill_between(x_line, y_line - band, y_line + band,
                                 color='#1f77b4', alpha=0.2, label='95% 信用区間')

        elif "ロジスティック回帰" in model_choice:
            x_line = np.linspace(0, 12, 100)
            y_line = 1 / (1 + np.exp(-(est_intercept + est_slope * x_line)))
            y_lo   = 1 / (1 + np.exp(-(est_intercept - 0.40 + (est_slope - 0.08) * x_line)))
            y_hi   = 1 / (1 + np.exp(-(est_intercept + 0.40 + (est_slope + 0.08) * x_line)))
            ax_cond.plot(x_line, y_line, color='#2ca02c', linewidth=2.5, label='健全である確率')
            ax_cond.fill_between(x_line, y_lo, y_hi, color='#2ca02c', alpha=0.2, label='95% 信用区間')
            ax_cond.set_ylim(-0.05, 1.05)
            ax_cond.axhline(0.5, color='gray', linestyle=':', linewidth=1)
            ax_cond.text(0.2, 0.52, '決定境界 (P=0.5)', fontsize=8, color='gray')

        else:  # ポアソン回帰
            x_line = np.linspace(0, 10, 100)
            y_line = np.exp(est_intercept + est_slope * x_line)
            y_lo   = np.exp(est_intercept - 0.20 + (est_slope - 0.04) * x_line)
            y_hi   = np.exp(est_intercept + 0.20 + (est_slope + 0.04) * x_line)
            ax_cond.plot(x_line, y_line, color='#ff7f0e', linewidth=2.5, label='予測される平均果実数')
            ax_cond.fill_between(x_line, y_lo, y_hi, color='#ff7f0e', alpha=0.2, label='95% 信用区間')

        ax_cond.set_xlabel(x_label)
        ax_cond.set_ylabel(y_label)
        ax_cond.legend(loc='upper left')
        show_fig(fig_cond)

        # 核心メッセージ
        st.info("""
💡 **【重要】GLMMとベイズは何が違う？**

上のRの構文を見てわかる通り、モデルの骨組み（数式）は一字一句変わっていません。
最大の違いは、**「裏側の計算アルゴリズムが『最尤推定法』から『MCMC法』になっただけ」**です。

**従来のGLMM（最尤推定法）**
もっともらしい「点（1つの値）」をパッと一発で探す計算方法。計算は速いですが、
データが少ない・複雑な場合はエラーで暴走（不収束）しやすく、
予測の「幅（不確実性）」を出すのが苦手です。

**階層ベイズ（MCMC法）**
「点」を探すのをやめて、PCのパワーで何万回もサイコロを振り、
確率の「山（分布）」を強引に作り出す計算方法。
どんなデータでも収束しやすく、自動的に「予測の幅（青い帯）」が得られます。

**「数式を新しく覚える必要はありません。裏の計算をMCMCに切り替えるだけです。」**
""")

    elif st.session_state.get("mcmc_model") is not None:
        st.warning(
            f"モデルが切り替わりました。"
            f"「{f_name} で MCMC サンプリングを開始する」ボタンを押してください。"
        )

# ============================================================
# タブ4：プーリングの違い
# ============================================================
with tab4:
    st.header("4. GLMとGLMMのアプローチの違い")
    st.info("⚙️ パラメータはサイドバーで変更できます。")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**❌ 全体プール (通常のGLM)**")
        fig_glm, ax_glm = plt.subplots(figsize=(5, 4))
        sns.regplot(
            data=df, x='肥料の投入量(kg)', y='収穫量(kg)',
            scatter=True, ax=ax_glm, color='black',
            scatter_kws={'alpha': 0.3}
        )
        ax_glm.set_title("全データを1本の回帰直線で近似")
        show_fig(fig_glm)

    with c2:
        st.markdown("**✅ 部分プール (GLMM/階層ベイズ)**")
        fig_glmm, ax_glmm = plt.subplots(figsize=(5, 4))
        for group in df['圃場'].unique():
            group_data = df[df['圃場'] == group]
            sns.regplot(
                data=group_data, x='肥料の投入量(kg)', y='収穫量(kg)',
                scatter=True, ci=None, ax=ax_glmm, label=group
            )
        ax_glmm.set_title("圃場ごとに切片を推定")
        ax_glmm.legend(fontsize=7)
        show_fig(fig_glmm)

# ============================================================
# タブ5：不確実性の評価
# 「簡易シミュレーション」と明示
# uncertainty の +1.0 にコメントを追加
# ============================================================
with tab5:
    st.header("5. ベイズ推定による「自信のなさ」の表現")
    st.caption(
        "⚠️ 注：ここで示すのは教育目的の簡易シミュレーションです。"
        "実際のMCMCは各パラメータの事後分布を連鎖的にサンプリングします。"
        "不確実性の幅（scale）は標準誤差に最小下限（+1.0）を加えた近似値です。"
    )

    mcmc_iterations = 2000
    mcmc_data = []
    for group, intercept in actual_intercepts.items():
        # 標準誤差の近似値。+1.0 はデータが極端に少ない場合の下限保証（教育目的の簡略化）
        uncertainty = np.sqrt(noise_var) / np.sqrt(n_samples) + 1.0
        samples = np.random.default_rng(0).normal(
            loc=intercept, scale=uncertainty, size=mcmc_iterations
        )
        temp_df = pd.DataFrame({
            'Iteration': range(mcmc_iterations),
            '圃場': group,
            '推定値': samples
        })
        mcmc_data.append(temp_df)
    df_mcmc = pd.concat(mcmc_data, ignore_index=True)

    col2_1, col2_2 = st.columns(2)
    with col2_1:
        st.subheader("🐛 トレースプロット")
        fig_trace, ax_trace = plt.subplots(figsize=(6, 4))
        sns.lineplot(
            data=df_mcmc, x='Iteration', y='推定値', hue='圃場',
            alpha=0.6, linewidth=0.5, ax=ax_trace
        )
        show_fig(fig_trace)

    with col2_2:
        st.subheader("📊 事後分布（山の形）")
        fig_post, ax_post = plt.subplots(figsize=(6, 4))
        sns.kdeplot(
            data=df_mcmc, x='推定値', hue='圃場',
            fill=True, alpha=0.5, ax=ax_post
        )
        show_fig(fig_post)

# ============================================================
# タブ6：縮小推定
# 事前分布の強さをスライダーで可変化
# ============================================================
with tab6:
    st.header("6. なぜベイズは計算が暴走しないのか？（縮小推定）")

    col3_1, col3_2 = st.columns([1, 2])
    with col3_1:
        n_field_d      = st.slider("畑Dの観測データ数",    1,  50,  2, key="t3_field_d")
        prior_strength = st.slider("事前分布の強さ（仮想サンプル数）", 1.0, 50.0, 10.0, step=1.0, key="t3_prior")
        global_mean    = st.slider("全体の平均（事前知識）", 300, 700, 500, key="t3_gmean")
        local_mean     = st.slider("畑Dの手元データ平均",   300, 900, 700, key="t3_lmean")

        weight         = n_field_d / (n_field_d + prior_strength)
        bayes_estimate = weight * local_mean + (1 - weight) * global_mean

        st.metric("縮小後のベイズ推定値", f"{bayes_estimate:.1f}")
        st.caption(f"データ重み: {weight:.2f} / 事前知識重み: {1-weight:.2f}")

    with col3_2:
        fig_shrink, ax_shrink = plt.subplots(figsize=(8, 4))
        ax_shrink.axvline(global_mean, color='gray',  linestyle='--', label='全体の平均（事前知識）')
        ax_shrink.axvline(local_mean,  color='red',   linestyle='--', label='畑Dの手元データ平均（極端）')
        ax_shrink.barh(
            [1, 2],
            [local_mean, bayes_estimate],
            color=['lightcoral', 'skyblue'],
            height=0.4
        )
        ax_shrink.set_yticks([1, 2])
        ax_shrink.set_yticklabels(["通常のモデル（GLM）", "階層ベイズの推定値"])
        x_lo = min(global_mean, local_mean, bayes_estimate) - 50
        x_hi = max(global_mean, local_mean, bayes_estimate) + 50
        ax_shrink.set_xlim(x_lo, x_hi)
        ax_shrink.legend(loc='upper left')
        ax_shrink.set_title(f"縮小効果（事前分布強さ={prior_strength:.0f}）")
        show_fig(fig_shrink)