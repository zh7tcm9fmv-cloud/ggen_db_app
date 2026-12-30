(function () {
  'use strict';

  var STORAGE_KEY = 'ggen_collections_v1';
  var USERNAME_KEY = 'ggen_collections_username';
  var SAVES_KEY = 'ggen_collections_saves_v1';
  var INCLUDE_ULT_KEY = 'ggen_collections_include_ult';
  var SAVE_SLOT_COUNT = 5;
  var LANG_STORAGE_KEY = 'ggen_lang';
  var MAX_LB = 3; /* unowned = -1, owned LB0..LB3 */
  var ULT_ICON = '/static/images/UI/UI_Common_Icon_ULT.webp';
  var EAGER_THUMB_COUNT = 16;

  var LB_ICONS = {
    None: '/static/images/UI/UI_Common_Icon_Grade_M_None.webp',
    Neutral: '/static/images/UI/UI_Common_Icon_Grade_M_Neutral.webp',
    Max: '/static/images/UI/UI_Common_Icon_Grade_M_Max.webp'
  };

  /* Same browse chrome as app.js list thumbs */
  var RARITY_BASE_MAP = {
    UR: '/static/images/UI/UI_Common_Tmb_Square_UR_Base.webp',
    SSR: '/static/images/UI/UI_Common_Tmb_Square_SSR_Base.webp',
    SR: '/static/images/UI/UI_Common_Tmb_Square_SR_Base.webp',
    R: '/static/images/UI/UI_Common_Tmb_Square_R_Base.webp',
    N: '/static/images/UI/UI_Common_Tmb_Square_None_Base.webp'
  };
  var RARITY_FRAME_MAP = {
    UR: '/static/images/UI/UI_Common_Tmb_Square_UR_Frame.webp',
    SSR: '/static/images/UI/UI_Common_Tmb_Square_SSR_Frame.webp',
    SR: '/static/images/UI/UI_Common_Tmb_Square_SR_Frame.webp',
    R: '/static/images/UI/UI_Common_Tmb_Square_R_Frame.webp',
    N: '/static/images/UI/UI_Common_Tmb_Square_None_Frame%20%236338.webp'
  };
  var TB_SUPPORTER_TB_BASE = '/static/images/UI/UI_Common_Tmb_Supporter_Base.webp';
  var SUPPORTER_TB_FRAME_MAP = {
    UR: {
      lr: '/static/images/UI/UI_Common_Tmb_Supporter_UR_Frame_01.webp',
      tb: '/static/images/UI/UI_Common_Tmb_Supporter_UR_Frame_02.webp'
    },
    SSR: {
      lr: '/static/images/UI/UI_Common_Tmb_Supporter_SSR_Frame_01.webp',
      tb: '/static/images/UI/UI_Common_Tmb_Supporter_SSR_Frame_02.webp'
    },
    SR: {
      lr: '/static/images/UI/UI_Common_Tmb_Supporter_SR_Frame_01.webp',
      tb: '/static/images/UI/UI_Common_Tmb_Supporter_SR_Frame_02.webp'
    },
    R: {
      lr: '/static/images/UI/UI_Common_Tmb_Supporter_R_Frame_01.webp',
      tb: '/static/images/UI/UI_Common_Tmb_Supporter_R_Frame_02.webp'
    },
    N: {
      lr: '/static/images/UI/UI_Common_Tmb_Supporter_N_Frame_01.webp',
      tb: '/static/images/UI/UI_Common_Tmb_Supporter_N_Frame_02.webp'
    }
  };

  /*
   * Locale strings — game terms from data/{LOCALE}/lang (m_help) / site T.*:
   * Units/Supporters/Limit Break/roles/Limited. Tool chrome aligned with existing app.js locale overlays.
   */
  var COL_T = {
    EN: {
      page_title: 'Hangar Collection — GGen Eternal Database',
      eyebrow: 'UR Acquisition Review',
      title: 'Hangar Collection',
      sub: 'Track UR unit and supporter possession\nTap a portrait to cycle not possessed → Limit Break 0 → MAX Limit Break (Ultimate: form ids, no LB)\nPossessing a unit covers its character',
      disclaimer:
        'Our website never reads your in-game account\nBandai Namco ID (BNID) auto-sync is not supported\nIt violates the official Terms of Service\nAdd Units and Supporters here manually\nThen generate a share code and save it as your collection\nNever share account credentials with any third-party site',
      disclaimer_label: 'Disclaimer',
      lang: 'Lang',
      support_alipay: 'Support on AlipayHK',
      support_kofi: 'Support on Ko-fi',
      alipay_modal_title: 'AlipayHK',
      alipay_modal_hint: 'Scan the QR code with AlipayHK to pay HK$50.00.',
      alipay_close: 'Close',
      units: 'Units',
      supporters: 'Supporters',
      role_all: 'All',
      role_attack: 'Attack Type',
      role_support: 'Support Type',
      role_durability: 'Durability Type',
      search_ph: 'Keyword or ID Search',
      paste_ids: 'Paste IDs',
      paste_title: 'Paste IDs',
      paste_blurb: 'Paste unit or supporter IDs (comma, space, or newline). Marks matching cards on this tab.',
      paste_lb_label: 'Mark as',
      paste_apply: 'Apply',
      paste_cancel: 'Cancel',
      paste_ok: 'Marked {n} · missing {miss}',
      paste_none: 'No matching IDs on this tab.',
      mark_hint: 'Tap: cycle LB · long-press / Shift+click: Max LB · Alt+click: clear · Paste IDs for bulk',
      select_lb0: 'Select All (LB0)',
      select_max: 'Select All (Max LB)',
      select_limited: 'Select All Limited (LB0)',
      reset_all: 'Reset All',
      save_image: 'Save as image',
      save_image_choose: 'Choose a style',
      save_image_regular: 'Regular',
      save_image_15: '1.5',
      share_x: 'Share on {x}',
      share_code: 'Save your collection',
      share_code_hint: 'Name it after you save. Team Builder Sync and Max CP use that saved slot.',
      share_code_ph: 'Paste a code to load',
      copy_share_code: 'Save collection',
      import_share_code: 'Load',
      share_code_copied: 'Code ready — name this collection to keep the slot (Team Builder Sync / Max CP).',
      share_code_fail: 'Could not create share code.\n{err}',
      share_import_ok: 'Imported {n} entries — save to a slot for Team Builder Sync / Max CP.',
      share_import_fail: 'Invalid or unknown share code.',
      share_import_confirm: 'Replace this browser’s Collections progress with the imported code?',
      share_save_name: 'Name this collection',
      share_save_slot: 'Save to slot',
      share_save_confirm: 'Save',
      share_save_skip: 'Not now',
      share_save_ok: 'Saved “{name}” to slot {i} · code {code}',
      share_save_need_name: 'Enter a collection name to save.',
      share_save_overwrite_confirm:
        'Slot “{name}” already has {old} entries. Replace with the current {neu} entries?',
      slot_empty: 'empty',
      slot_label: '{i}. {name}',
      username: 'Player name',
      username_ph: 'Your in-game name',
      share_need_name: 'Enter your player name to include it on X.',
      share_paste_hint: 'Image copied — paste it into your X post (Ctrl+V / ⌘V).',
      share_attach_hint: 'Image downloaded — attach it to your X post.',
      share_done: 'Shared.',
      share_fail: 'Could not share.\n{err}',
      share_cancel: 'Share cancelled.',
      possession: 'Possession',
      /* m_help: Ultimate Units — short ULT matches in-game ULT Alteration label */
      ult_incl: 'incl. ULT',
      ult_excl: 'excl. ULT',
      ult_toggle_aria: 'Include Ultimate Units in possession %',
      ult_alt_off: 'Alt off',
      ult_alt_50: 'Alt 50',
      ult_alt_100: 'Alt 100',
      ult_alt_cycle_aria: 'Cycle ULT Alteration (off / 50 / 100)',
      complete: 'COMPLETE',
      complete_max: 'MAX LIMIT BREAK',
      owned: 'Possessed',
      max_lb: 'Max Limit Break',
      report_max_lb: 'Max Limit Break',
      lb_progress: 'Limit Break',
      role_owned: '{role}',
      limited: 'Limited',
      skill_hp: 'HP Restoration',
      skill_en: 'EN Restoration',
      skill_hybrid: 'Hybrid',
      loading: 'Loading UR catalog…',
      load_fail: 'Catalog load failed — is the Flask app running? ({err})',
      loaded: 'Loaded {units} units · {supporters} supporters',
      showing: 'Showing {n} / {total} UR {type} · tap to cycle LB',
      no_match: 'No matches for this filter.',
      reset_confirm: 'Reset all {type} ownership on this device?',
      generating: 'Generating…',
      save_fail: 'Could not generate image.\n{err}',
      preview_msg: 'If download does not start, long-press (mobile) or right-click the image and choose Save image.',
      download: 'Download',
      close: 'Close',
      foot: 'UR units. Tap ULT on the Possession cell to include or exclude Ultimate Units from the %. Ultimate cycles form ids (not Limit Break). Transform alternates excluded. Progress is saved in this browser only.',
      report_title: 'Collections Report',
      brand_line: 'GGEN ETERNAL DATABASE  ·  SD Gundam G Generation',
      owned_line: 'Possessed {owned} / {total} · Limit Break {lb} / {lbMax}',
      share_body:
        'GGEN ETERNAL DATABASE — Collections Report\n· UR Units {u_pct}% ({u_owned}/{u_total}) · LB {u_lb}/{u_lbMax}\n· UR Supporters {s_pct}% ({s_owned}/{s_total}) · LB {s_lb}/{s_lbMax}\nTrack yours + join the anonymous census so community charts grow:\n{url}\n#GundamEternal #ジージェネエターナル',
      share_body_named:
        'GGEN ETERNAL DATABASE — Collections Report\n{name}\n· UR Units {u_pct}% ({u_owned}/{u_total}) · LB {u_lb}/{u_lbMax}\n· UR Supporters {s_pct}% ({s_owned}/{s_total}) · LB {s_lb}/{s_lbMax}\nTrack yours + join the anonymous census so community charts grow:\n{url}\n#GundamEternal #ジージェネエターナル',
      noun_units: 'units',
      noun_supporters: 'supporters',
      unowned: 'Not possessed',
      census_title: 'Community census',
      census_blurb:
        'Anonymous community stats. Choose a unique display name. Graphs never show names. Saving an image, sharing on X, or generating a share code also updates your census.',
      census_optin: '',
      census_submit: 'Submit / update census',
      census_hist_title: 'Player collection depth',
      census_own_title: 'Most collected {type}',
      census_hist_hint:
        'Each bar = how many players whose Possession % (owned ÷ catalog) falls in that range — same as the Possession gauge. Units and Supporters each have their own chart (switch tabs).',
      census_own_hint:
        'Sorted least → most collected (left → right). Height = total possession points in the census (not possessed = 0 · Max Limit Break = 4). Hover a bar (or click on mobile) for details.',
      census_own_tip: '{pts} pts · {owned} have it · avg {avg} / 4',
      census_y_owned: 'Pts',
      census_need_optin: 'Check the opt-in box to contribute.',
      census_need_name: 'Enter a display name first (unique across contributors).',
      census_ok: 'Census saved as “{name}” · {n} snapshots.',
      census_updated: 'Census updated for “{name}” · {n} snapshots.',
      census_name_taken: 'That display name is already used. Pick another.',
      census_fail: 'Census submit failed.\n{err}',
      census_empty: 'No opt-in snapshots yet — be the first.',
      census_meta: '{n} anonymous snapshots · board: {board}',
      census_loading: 'Loading census…',
      saves_title: 'Saved Collections',
      save_slot_ph: 'Collection name',
      save_slot: 'Save',
      load_slot: 'Load',
      clear_slot: 'Clear',
      save_slot_ok: 'Saved “{name}”.',
      load_slot_ok: 'Loaded “{name}” ({n} entries).',
      load_slot_empty: 'That slot is empty.',
      load_slot_confirm: 'Replace this browser’s current Collections with “{name}”?',
      clear_slot_ok: 'Cleared slot {i}.',
      default_save_name: 'Collection {i}',
      maxcp_shortcut: 'Max CP',
      maxcp_shortcut_tip: 'Find max CP squads in Team Builder from this saved collection',
      maxcp_ask: 'Would you like to find out your max CP squads?',
      maxcp_ask_body: 'Reaching 500k CP would net you 100 gems from the missions, and you can reach higher profile achievements.',
      maxcp_ask_yes: 'Yes',
      maxcp_ask_no: 'Not now',
      special_design: 'Special Design',
      classic: 'Classic',
      nav_section: 'Section',
      nav_char: 'Characters',
      nav_unit: 'Units',
      nav_supporter: 'Supporters',
      nav_ranking: 'Ranking',
      nav_mod: 'Modifications',
      nav_stage: 'Stages',
      nav_master_league: 'Master League',
      nav_calc: 'Damage Simulator',
      nav_tb: 'Team Builder',
      nav_latest: 'Latest Release',
      nav_banner: 'Unit Assembly',
      nav_investment: 'Investment Priority',
      nav_collections: 'Collections',
      nav_game_news: 'Game News'
    },
    JA: {
      page_title: '格納庫コレクション — GGen Eternal Database',
      eyebrow: 'UR取得進捗',
      title: '格納庫コレクション',
      sub: 'URユニット／サポーターの所持を記録\nタップで未所持 → 限界突破0 → 限界突破MAX\nユニット所持はキャラクター所持も含みます',
      disclaimer:
        '当サイトはゲームアカウントからデータを取得しません\nBANDAI NAMCO ID（BNID）による自動同期は非対応です\n公式利用規約に抵触するためです\nユニット／サポーターはここで手動登録してください\nその後、共有コードを生成してコレクションとして保存してください\nアカウント情報を第三者サイトに入力しないでください',
      disclaimer_label: '注意',
      lang: '言語',
      support_alipay: 'AlipayHKで支援',
      support_kofi: 'Ko-fiで支援',
      alipay_modal_title: 'AlipayHK',
      alipay_modal_hint: 'AlipayHKアプリでQRコードを読み取り、HK$50.00をお支払いください。',
      alipay_close: '閉じる',
      units: 'ユニット',
      supporters: 'サポーター',
      role_all: 'すべて',
      role_attack: '攻撃型',
      role_support: '支援型',
      role_durability: '耐久型',
      search_ph: '名前またはIDで検索…',
      paste_ids: 'IDを貼付',
      paste_title: 'IDを貼り付け',
      paste_blurb: 'ユニット／支援のIDを貼り付け（カンマ・空白・改行）。このタブの一致カードを所持にします。',
      paste_lb_label: '設定',
      paste_apply: '適用',
      paste_cancel: 'キャンセル',
      paste_ok: '{n}件を設定 · 不明 {miss}',
      paste_none: 'このタブに一致するIDがありません。',
      mark_hint: 'タップ：LB切替 · 長押し／Shift+クリック：最大LB · Alt+クリック：解除 · ID貼付で一括',
      select_lb0: 'すべて選択（LB0）',
      select_max: 'すべて選択（限界突破MAX）',
      select_limited: '期間限定をすべて選択（LB0）',
      reset_all: 'すべてリセット',
      save_image: '画像で保存',
      save_image_choose: 'デザインを選ぶ',
      save_image_regular: '通常',
      save_image_15: '1.5',
      share_x: '{x}でシェア',
      share_code: 'コレクションを保存',
      share_code_hint: '保存したあと名前を付けてください。チームビルダーの同期と最大戦闘力は、その保存スロットを使います。',
      share_code_ph: 'コードを貼り付けて読み込む',
      copy_share_code: 'コレクションを保存',
      import_share_code: '読み込む',
      share_code_copied: 'コードを用意しました — 名前を付けてスロットに保存（チームビルダー同期／最大戦闘力に必要）。',
      share_code_fail: '共有コードを作成できませんでした。\n{err}',
      share_import_ok: '{n}件をインポートしました — チームビルダー同期／最大戦闘力用にスロットへ保存してください。',
      share_import_fail: '無効または不明な共有コードです。',
      share_import_confirm: 'このブラウザのコレクション記録をインポート内容で置き換えますか？',
      share_save_name: 'コレクション名',
      share_save_slot: '保存スロット',
      share_save_confirm: '保存',
      share_save_skip: 'いまはしない',
      share_save_ok: '「{name}」をスロット {i} に保存 · コード {code}',
      share_save_need_name: '保存するにはコレクション名を入力してください。',
      share_save_overwrite_confirm:
        'スロット「{name}」には既に {old} 件あります。現在の {neu} 件で置き換えますか？',
      slot_empty: '空き',
      slot_label: '{i}. {name}',
      username: 'プレイヤー名',
      username_ph: 'ゲーム内のプレイヤー名',
      share_need_name: 'Xに含めるプレイヤー名を入力してください。',
      share_paste_hint: '画像をコピーしました。Xの投稿に貼り付けてください（Ctrl+V / ⌘V）。',
      share_attach_hint: '画像をダウンロードしました。Xの投稿に添付してください。',
      share_done: 'シェアしました。',
      share_fail: 'シェアできませんでした。\n{err}',
      share_cancel: 'シェアをキャンセルしました。',
      possession: '所持率',
      /* m_help: アルティメットユニット · ULT改造 */
      ult_incl: 'ULT含む',
      ult_excl: 'ULT除く',
      ult_toggle_aria: '所持率にアルティメットユニットを含める',
      ult_alt_off: '改造なし',
      ult_alt_50: '改造 LV50',
      ult_alt_100: '改造 LV100',
      ult_alt_cycle_aria: 'ULT改造レベルを切替（なし / 50 / 100）',
      complete: 'コンプリート',
      complete_max: '限界突破コンプリート',
      owned: '所持',
      max_lb: '限界突破MAX',
      report_max_lb: '限界突破MAX',
      lb_progress: '限界突破',
      role_owned: '{role}',
      limited: '期間限定',
      skill_hp: 'HP回復',
      skill_en: 'EN回復',
      skill_hybrid: 'Hybrid',
      loading: 'URカタログを読み込み中…',
      load_fail: 'カタログの読み込みに失敗しました（Flask起動を確認）: {err}',
      loaded: '読込 {units} ユニット · {supporters} サポーター',
      showing: '表示 {n} / {total} UR {type} · タップでLB切替',
      no_match: '条件に一致する結果がありません。',
      reset_confirm: 'この端末の{type}所持記録をすべてリセットしますか？',
      generating: '生成中…',
      save_fail: '画像を生成できませんでした。\n{err}',
      preview_msg: 'ダウンロードが始まらない場合は、長押し（スマホ）または右クリックで画像を保存してください。',
      download: 'ダウンロード',
      close: '閉じる',
      foot: 'URユニット。所持率セルのULTでアルティメットユニットの含め／除外を切替。ULTは限界突破ではなく形態ID切替。変形形態は除外。記録はこのブラウザのみ。',
      report_title: 'コレクションレポート',
      brand_line: 'GGEN ETERNAL DATABASE  ·  SD Gundam G Generation',
      owned_line: '所持 {owned} / {total} · 限界突破 {lb} / {lbMax}',
      share_body:
        'GGEN ETERNAL DATABASE — コレクションレポート\n· URユニット 所持率 {u_pct}%（{u_owned}/{u_total}）· 限界突破 {u_lb}/{u_lbMax}\n· UR支援 所持率 {s_pct}%（{s_owned}/{s_total}）· 限界突破 {s_lb}/{s_lbMax}\nあなたも記録＆匿名センサスに参加してグラフを豊かに：\n{url}\n#GundamEternal #ジージェネエターナル',
      share_body_named:
        'GGEN ETERNAL DATABASE — コレクションレポート\n{name}\n· URユニット 所持率 {u_pct}%（{u_owned}/{u_total}）· 限界突破 {u_lb}/{u_lbMax}\n· UR支援 所持率 {s_pct}%（{s_owned}/{s_total}）· 限界突破 {s_lb}/{s_lbMax}\nあなたも記録＆匿名センサスに参加してグラフを豊かに：\n{url}\n#GundamEternal #ジージェネエターナル',
      noun_units: '機',
      noun_supporters: '体',
      unowned: '未所持',
      census_title: 'コミュニティセンサス',
      census_blurb:
        '匿名のコミュニティ統計です。表示名は一意。グラフに名前は出ません。画像保存・X共有・共有コード生成時にもセンサスが更新されます。',
      census_optin: '',
      census_submit: 'センサスを送信／更新',
      census_hist_title: 'プレイヤーのコレクション深度',
      census_own_title: '所持が多い{type}',
      census_hist_hint:
        '各棒＝その所持％（所持数÷カタログ）帯にいる人数。上部の所持率ゲージと同じ基準。ユニット／支援はタブ切替で別集計。',
      census_own_hint:
        '所持ポイントが少ない順（左→右）。高さ＝センサス内の合計所持ポイント（未所持=0・限界突破MAX=4）。棒にホバー（スマホはタップ）で詳細表示。',
      census_own_tip: '{pts}pt · 所持 {owned}人 · 平均 {avg} / 4',
      census_y_owned: 'Pt',
      census_need_optin: '',
      census_need_name: '先に表示名を入力してください（他者と重複不可）。',
      census_ok: '「{name}」としてセンサスを保存しました · {n}件。',
      census_updated: '「{name}」のセンサスを更新しました · {n}件。',
      census_name_taken: 'その表示名は使用中です。別の名前を選んでください。',
      census_fail: 'センサス送信に失敗しました。\n{err}',
      census_empty: 'まだセンサスのスナップショットがありません。',
      census_meta: '匿名スナップショット {n}件 · 対象: {board}',
      census_loading: 'センサス読み込み中…',
      saves_title: '保存したコレクション',
      save_slot_ph: 'コレクション名',
      save_slot: '保存',
      load_slot: '読込',
      clear_slot: 'クリア',
      save_slot_ok: '「{name}」を保存しました。',
      load_slot_ok: '「{name}」を読み込みました（{n}件）。',
      load_slot_empty: 'このスロットは空です。',
      load_slot_confirm: '現在のコレクションを「{name}」で置き換えますか？',
      clear_slot_ok: 'スロット {i} をクリアしました。',
      default_save_name: 'コレクション {i}',
      maxcp_shortcut: '最大CP',
      maxcp_shortcut_tip: 'この保存済みコレクションでチーム編成を開き、最大CP編成を確認する',
      maxcp_ask: '最大CP編成を確認しますか？',
      maxcp_ask_body: 'CP 50万に到達すると、ミッションからダイヤ100個を獲得でき、より上位のプロフィール実績にも届きます。',
      maxcp_ask_yes: 'はい',
      maxcp_ask_no: 'いまはしない',
      special_design: '特設デザイン',
      classic: 'Classic',
      nav_section: 'セクション',
      nav_char: 'キャラクター',
      nav_unit: 'ユニット',
      nav_supporter: 'サポーター',
      nav_ranking: 'ランキング',
      nav_mod: 'オプションパーツ',
      nav_stage: 'ステージ',
      nav_master_league: 'マスターリーグ',
      nav_calc: 'ダメージシミュレーター',
      nav_tb: 'チーム編成',
      nav_latest: '最新登場',
      nav_banner: 'ピックアップガシャ',
      nav_investment: '投資優先度',
      nav_collections: 'コレクション',
      nav_game_news: 'ゲームニュース'
    },
    TW: {
      page_title: '格納庫收藏 — GGen Eternal Database',
      eyebrow: 'UR獲取進度',
      title: '格納庫收藏',
      sub: '記錄 UR 單位與支援人員持有狀態\n點選肖像可循環：未持有 → 突破界限 0 → 突破界限 MAX\n持有單位即視為持有角色',
      disclaimer:
        '本網站不會讀取您的遊戲帳號資料\n不支援以 BANDAI NAMCO ID（BNID）自動同步收藏\n此作法違反官方服務條款\n請在此手動登記單位／支援人員\n然後生成分享代碼並存成您的收藏\n切勿將帳號密碼提供給任何第三方網站',
      disclaimer_label: '注意',
      lang: '語言',
      support_alipay: '以 AlipayHK 支持',
      support_kofi: '在 Ko-fi 支持',
      alipay_modal_title: 'AlipayHK',
      alipay_modal_hint: '請使用 AlipayHK 掃描二維碼付款（港幣 50.00 元）。',
      alipay_close: '關閉',
      units: '單位',
      supporters: '支援人員',
      role_all: '全部',
      role_attack: '攻擊型',
      role_support: '支援型',
      role_durability: '耐久型',
      search_ph: '搜尋：名稱或 ID…',
      paste_ids: '貼上 ID',
      paste_title: '貼上 ID',
      paste_blurb: '貼上單位或支援人員 ID（逗號、空白或換行）。會標記本分頁相符的卡片。',
      paste_lb_label: '標記為',
      paste_apply: '套用',
      paste_cancel: '取消',
      paste_ok: '已標記 {n} · 找不到 {miss}',
      paste_none: '本分頁沒有相符的 ID。',
      mark_hint: '點擊：循環突破界限 · 長按／Shift+點擊：最大突破界限 · Alt+點擊：清除 · 可貼上 ID 批次標記',
      select_lb0: '全選（LB0）',
      select_max: '全選（突破界限 MAX）',
      select_limited: '全選期間限定（LB0）',
      reset_all: '全部重設',
      save_image: '儲存圖片',
      save_image_choose: '選擇樣式',
      save_image_regular: '一般',
      save_image_15: '1.5',
      share_x: '分享至 {x}',
      share_code: '儲存你的收藏',
      share_code_hint: '儲存後請命名。隊伍編組同步與最高戰鬥力會使用這個已儲存欄位。',
      share_code_ph: '貼上代碼以載入',
      copy_share_code: '儲存收藏',
      import_share_code: '讀取',
      share_code_copied: '代碼已準備 — 請命名後存入欄位（隊伍編組同步／最高戰鬥力需要）。',
      share_code_fail: '無法建立分享代碼。\n{err}',
      share_import_ok: '已匯入 {n} 筆 — 請存入欄位，隊伍編組同步／最高戰鬥力才會用到。',
      share_import_fail: '無效或未知的分享代碼。',
      share_import_confirm: '要用匯入的代碼取代此瀏覽器的收藏進度嗎？',
      share_save_name: '為此收藏命名',
      share_save_slot: '存入欄位',
      share_save_confirm: '儲存',
      share_save_skip: '暫時不要',
      share_save_ok: '已將「{name}」存入欄位 {i} · 代碼 {code}',
      share_save_need_name: '請輸入收藏名稱後再儲存。',
      share_save_overwrite_confirm: '欄位「{name}」已有 {old} 筆。要用目前的 {neu} 筆取代嗎？',
      slot_empty: '空',
      slot_label: '{i}. {name}',
      username: '玩家名稱',
      username_ph: '遊戲內的玩家名稱',
      share_need_name: '請輸入要一併分享到 X 的玩家名稱。',
      share_paste_hint: '已複製圖片 — 請貼到 X 貼文（Ctrl+V / ⌘V）。',
      share_attach_hint: '已下載圖片 — 請附加到 X 貼文。',
      share_done: '已分享。',
      share_fail: '無法分享。\n{err}',
      share_cancel: '已取消分享。',
      possession: '持有率',
      /* m_help: 終極單位 · ULT改造 */
      ult_incl: '含ULT',
      ult_excl: '不含ULT',
      ult_toggle_aria: '持有率是否包含終極單位',
      ult_alt_off: '無改造',
      ult_alt_50: '改造 LV50',
      ult_alt_100: '改造 LV100',
      ult_alt_cycle_aria: '切換 ULT改造等級（無 / 50 / 100）',
      complete: '全收集',
      complete_max: '突破界限全滿',
      owned: '持有',
      max_lb: '突破界限 MAX',
      report_max_lb: '突破界限 MAX',
      lb_progress: '突破界限',
      role_owned: '{role}',
      limited: '期間限定',
      skill_hp: 'HP恢復',
      skill_en: 'EN恢復',
      skill_hybrid: 'Hybrid',
      loading: '正在載入 UR 目錄…',
      load_fail: '目錄載入失敗 — 請確認 Flask 是否運行（{err}）',
      loaded: '已載入 {units} 單位 · {supporters} 支援人員',
      showing: '顯示 {n} / {total} UR {type} · 點選切換突破界限',
      no_match: '沒有符合條件的結果。',
      reset_confirm: '要重設本機全部{type}持有記錄嗎？',
      generating: '產生中…',
      save_fail: '無法產生圖片。\n{err}',
      preview_msg: '若未開始下載，請長按（手機）或右鍵選擇儲存圖片。',
      download: '下載',
      close: '關閉',
      foot: 'UR 單位。點持有率上的 ULT 可切換是否計入終極單位。終極單位以形態 ID 切換（非突破界限）。不含變形形態。進度僅保存在此瀏覽器。',
      report_title: '收藏報告',
      brand_line: 'GGEN ETERNAL DATABASE  ·  SD Gundam G Generation',
      owned_line: '持有 {owned} / {total} · 突破界限 {lb} / {lbMax}',
      share_body:
        'GGEN ETERNAL DATABASE — 收藏報告\n· UR 單位 持有率 {u_pct}%（{u_owned}/{u_total}）· 突破界限 {u_lb}/{u_lbMax}\n· UR 支援人員 持有率 {s_pct}%（{s_owned}/{s_total}）· 突破界限 {s_lb}/{s_lbMax}\n一起追蹤收藏，並加入匿名普查豐富社群圖表：\n{url}\n#GundamEternal #ジージェネエターナル',
      share_body_named:
        'GGEN ETERNAL DATABASE — 收藏報告\n{name}\n· UR 單位 持有率 {u_pct}%（{u_owned}/{u_total}）· 突破界限 {u_lb}/{u_lbMax}\n· UR 支援人員 持有率 {s_pct}%（{s_owned}/{s_total}）· 突破界限 {s_lb}/{s_lbMax}\n一起追蹤收藏，並加入匿名普查豐富社群圖表：\n{url}\n#GundamEternal #ジージェネエターナル',
      noun_units: '機',
      noun_supporters: '個',
      unowned: '未持有',
      census_title: '社群普查',
      census_blurb: '匿名社群統計。顯示名稱須唯一。圖表不顯示名稱。儲存圖片、分享至 X 或產生分享代碼時也會更新普查。',
      census_optin: '',
      census_submit: '送出／更新普查',
      census_hist_title: '玩家收藏深度',
      census_own_title: '最多持有{type}',
      census_hist_hint:
        '每根長條＝持有率％（持有數÷目錄）落在該區間的人數——與上方持有率量表相同。單位／支援人員請切換分頁分別查看。',
      census_own_hint:
        '依持有點數由低到高（左→右）。高度＝普查內合計持有點數（未持有=0・突破界限 MAX=4）。懸停長條（手機點擊）可查看詳情。',
      census_own_tip: '{pts} 點 · 持有 {owned} 人 · 平均 {avg} / 4',
      census_y_owned: '點',
      census_need_optin: '',
      census_need_name: '請先輸入顯示名稱（不可與其他人重複）。',
      census_ok: '已以「{name}」儲存普查 · {n} 筆快照。',
      census_updated: '已更新「{name}」的普查 · {n} 筆快照。',
      census_name_taken: '此顯示名稱已被使用，請換一個。',
      census_fail: '普查送出失敗。\n{err}',
      census_empty: '尚無普查快照 — 歡迎成為第一位。',
      census_meta: '{n} 筆匿名快照 · 板面: {board}',
      census_loading: '正在載入普查…',
      saves_title: '已儲存的收藏',
      save_slot_ph: '收藏名稱',
      save_slot: '儲存',
      load_slot: '讀取',
      clear_slot: '清除',
      save_slot_ok: '已儲存「{name}」。',
      load_slot_ok: '已讀取「{name}」（{n} 筆）。',
      load_slot_empty: '此欄位是空的。',
      load_slot_confirm: '要用「{name}」取代目前的收藏嗎？',
      clear_slot_ok: '已清除欄位 {i}。',
      default_save_name: '收藏 {i}',
      maxcp_shortcut: '最大 CP',
      maxcp_shortcut_tip: '以這份已儲存收藏開啟隊伍編成，查看最大 CP 隊伍',
      maxcp_ask: '要查看你的最大 CP 隊伍嗎？',
      maxcp_ask_body: '達到 50 萬 CP 可從任務獲得 100 顆鑽石，也能解鎖更高的個人檔案成就。',
      maxcp_ask_yes: '好',
      maxcp_ask_no: '暫時不要',
      special_design: '特別設計',
      classic: 'Classic',
      nav_section: '區塊',
      nav_char: '角色',
      nav_unit: '單位',
      nav_supporter: '支援人員',
      nav_ranking: '排行',
      nav_mod: '選擇性零件',
      nav_stage: '關卡',
      nav_master_league: '大師聯盟',
      nav_calc: '損傷模擬器',
      nav_tb: '隊伍編成',
      nav_latest: '最新登場',
      nav_banner: '機體補給',
      nav_investment: '投資優先度',
      nav_collections: '收藏',
      nav_game_news: '遊戲公告'
    },
    HK: {
      page_title: '格納庫收藏 — GGen Eternal Database',
      eyebrow: 'UR獲取進度',
      title: '格納庫收藏',
      sub: '記錄 UR 單位與支援人員持有狀態\n點選肖像可循環：未持有 → 突破界限 0 → 突破界限 MAX\n持有單位即視為持有角色',
      disclaimer:
        '本網站不會讀取您的遊戲帳號資料\n不支援以 BANDAI NAMCO ID（BNID）自動同步收藏\n此作法違反官方服務條款\n請在此手動登記單位／支援人員\n然後生成分享代碼並存成您的收藏\n切勿將帳號密碼提供給任何第三方網站',
      disclaimer_label: '注意',
      lang: '語言',
      support_alipay: '以 AlipayHK 支持',
      support_kofi: '在 Ko-fi 支持',
      alipay_modal_title: 'AlipayHK',
      alipay_modal_hint: '請使用 AlipayHK 掃描二維碼付款（港幣 50.00 元）。',
      alipay_close: '關閉',
      units: '單位',
      supporters: '支援人員',
      role_all: '全部',
      role_attack: '攻擊型',
      role_support: '支援型',
      role_durability: '耐久型',
      search_ph: '搜尋：名稱或 ID…',
      paste_ids: '貼上 ID',
      paste_title: '貼上 ID',
      paste_blurb: '貼上單位或支援人員 ID（逗號、空白或換行）。會標記本分頁相符的卡片。',
      paste_lb_label: '標記為',
      paste_apply: '套用',
      paste_cancel: '取消',
      paste_ok: '已標記 {n} · 找不到 {miss}',
      paste_none: '本分頁沒有相符的 ID。',
      mark_hint: '點擊：循環突破界限 · 長按／Shift+點擊：最大突破界限 · Alt+點擊：清除 · 可貼上 ID 批次標記',
      select_lb0: '全選（LB0）',
      select_max: '全選（突破界限 MAX）',
      select_limited: '全選期間限定（LB0）',
      reset_all: '全部重設',
      save_image: '儲存圖片',
      save_image_choose: '選擇樣式',
      save_image_regular: '一般',
      save_image_15: '1.5',
      share_x: '分享至 {x}',
      share_code: '儲存你的收藏',
      share_code_hint: '儲存後請命名。隊伍編組同步與最高戰鬥力會使用這個已儲存欄位。',
      share_code_ph: '貼上代碼以載入',
      copy_share_code: '儲存收藏',
      import_share_code: '讀取',
      share_code_copied: '代碼已準備 — 請命名後存入欄位（隊伍編組同步／最高戰鬥力需要）。',
      share_code_fail: '無法建立分享代碼。\n{err}',
      share_import_ok: '已匯入 {n} 筆 — 請存入欄位，隊伍編組同步／最高戰鬥力才會用到。',
      share_import_fail: '無效或未知的分享代碼。',
      share_import_confirm: '要用匯入的代碼取代此瀏覽器的收藏進度嗎？',
      share_save_name: '為此收藏命名',
      share_save_slot: '存入欄位',
      share_save_confirm: '儲存',
      share_save_skip: '暫時不要',
      share_save_ok: '已將「{name}」存入欄位 {i} · 代碼 {code}',
      share_save_need_name: '請輸入收藏名稱後再儲存。',
      share_save_overwrite_confirm: '欄位「{name}」已有 {old} 筆。要用目前的 {neu} 筆取代嗎？',
      slot_empty: '空',
      slot_label: '{i}. {name}',
      username: '玩家名稱',
      username_ph: '遊戲內的玩家名稱',
      share_need_name: '請輸入要一併分享到 X 的玩家名稱。',
      share_paste_hint: '已複製圖片 — 請貼到 X 貼文（Ctrl+V / ⌘V）。',
      share_attach_hint: '已下載圖片 — 請附加到 X 貼文。',
      share_done: '已分享。',
      share_fail: '無法分享。\n{err}',
      share_cancel: '已取消分享。',
      possession: '持有率',
      /* m_help: 終極單位 · ULT改造 */
      ult_incl: '含ULT',
      ult_excl: '不含ULT',
      ult_toggle_aria: '持有率是否包含終極單位',
      ult_alt_off: '無改造',
      ult_alt_50: '改造 LV50',
      ult_alt_100: '改造 LV100',
      ult_alt_cycle_aria: '切換 ULT改造等級（無 / 50 / 100）',
      complete: '全收集',
      complete_max: '突破界限全滿',
      owned: '持有',
      max_lb: '突破界限 MAX',
      report_max_lb: '突破界限 MAX',
      lb_progress: '突破界限',
      role_owned: '{role}',
      limited: '期間限定',
      skill_hp: 'HP恢復',
      skill_en: 'EN恢復',
      skill_hybrid: 'Hybrid',
      loading: '正在載入 UR 目錄…',
      load_fail: '目錄載入失敗 — 請確認 Flask 是否運行（{err}）',
      loaded: '已載入 {units} 單位 · {supporters} 支援人員',
      showing: '顯示 {n} / {total} UR {type} · 點選切換突破界限',
      no_match: '沒有符合條件的結果。',
      reset_confirm: '要重設本機全部{type}持有記錄嗎？',
      generating: '產生中…',
      save_fail: '無法產生圖片。\n{err}',
      download: '下載',
      close: '關閉',
      preview_msg: '若未開始下載，請長按（手機）或右鍵選擇儲存圖片。',
      foot: 'UR 單位。點持有率上的 ULT 可切換是否計入終極單位。終極單位以形態 ID 切換（非突破界限）。不含變形形態。進度僅保存在此瀏覽器。',
      report_title: '收藏報告',
      brand_line: 'GGEN ETERNAL DATABASE  ·  SD Gundam G Generation',
      owned_line: '持有 {owned} / {total} · 突破界限 {lb} / {lbMax}',
      share_body:
        'GGEN ETERNAL DATABASE — 收藏報告\n· UR 單位 持有率 {u_pct}%（{u_owned}/{u_total}）· 突破界限 {u_lb}/{u_lbMax}\n· UR 支援人員 持有率 {s_pct}%（{s_owned}/{s_total}）· 突破界限 {s_lb}/{s_lbMax}\n一起追蹤收藏，並加入匿名普查豐富社群圖表：\n{url}\n#GundamEternal #ジージェネエターナル',
      share_body_named:
        'GGEN ETERNAL DATABASE — 收藏報告\n{name}\n· UR 單位 持有率 {u_pct}%（{u_owned}/{u_total}）· 突破界限 {u_lb}/{u_lbMax}\n· UR 支援人員 持有率 {s_pct}%（{s_owned}/{s_total}）· 突破界限 {s_lb}/{s_lbMax}\n一起追蹤收藏，並加入匿名普查豐富社群圖表：\n{url}\n#GundamEternal #ジージェネエターナル',
      noun_units: '機',
      noun_supporters: '個',
      unowned: '未持有',
      census_title: '社群普查',
      census_blurb: '匿名社群統計。顯示名稱須唯一。圖表不顯示名稱。儲存圖片、分享至 X 或產生分享代碼時也會更新普查。',
      census_optin: '',
      census_submit: '送出／更新普查',
      census_hist_title: '玩家收藏深度',
      census_own_title: '最多持有{type}',
      census_hist_hint:
        '每根長條＝持有率％（持有數÷目錄）落在該區間的人數——與上方持有率量表相同。單位／支援人員請切換分頁分別查看。',
      census_own_hint:
        '依持有點數由低到高（左→右）。高度＝普查內合計持有點數（未持有=0・突破界限 MAX=4）。懸停長條（手機點擊）可查看詳情。',
      census_own_tip: '{pts} 點 · 持有 {owned} 人 · 平均 {avg} / 4',
      census_y_owned: '點',
      census_need_optin: '',
      census_need_name: '請先輸入顯示名稱（不可與其他人重複）。',
      census_ok: '已以「{name}」儲存普查 · {n} 筆快照。',
      census_updated: '已更新「{name}」的普查 · {n} 筆快照。',
      census_name_taken: '此顯示名稱已被使用，請換一個。',
      census_fail: '普查送出失敗。\n{err}',
      census_empty: '尚無普查快照 — 歡迎成為第一位。',
      census_meta: '{n} 筆匿名快照 · 板面: {board}',
      census_loading: '正在載入普查…',
      saves_title: '已儲存的收藏',
      save_slot_ph: '收藏名稱',
      save_slot: '儲存',
      load_slot: '讀取',
      clear_slot: '清除',
      save_slot_ok: '已儲存「{name}」。',
      load_slot_ok: '已讀取「{name}」（{n} 筆）。',
      load_slot_empty: '此欄位是空的。',
      load_slot_confirm: '要用「{name}」取代目前的收藏嗎？',
      clear_slot_ok: '已清除欄位 {i}。',
      default_save_name: '收藏 {i}',
      maxcp_shortcut: '最大 CP',
      maxcp_shortcut_tip: '以這份已儲存收藏開啟隊伍編成，查看最大 CP 隊伍',
      maxcp_ask: '要查看你的最大 CP 隊伍嗎？',
      maxcp_ask_body: '達到 50 萬 CP 可從任務獲得 100 顆鑽石，也能解鎖更高的個人檔案成就。',
      maxcp_ask_yes: '好',
      maxcp_ask_no: '暫時不要',
      special_design: '特別設計',
      classic: 'Classic',
      nav_section: '區塊',
      nav_char: '角色',
      nav_unit: '單位',
      nav_supporter: '支援人員',
      nav_ranking: '排行',
      nav_mod: '選擇性零件',
      nav_stage: '關卡',
      nav_master_league: '大師聯盟',
      nav_calc: '損傷模擬器',
      nav_tb: '隊伍編成',
      nav_latest: '最新登場',
      nav_banner: '機體補給',
      nav_investment: '投資優先度',
      nav_collections: '收藏',
      nav_game_news: '遊戲公告'
    },
    KR: {
      page_title: '격납고 컬렉션 — GGen Eternal Database',
      eyebrow: 'UR 입수 점검',
      title: '격납고 컬렉션',
      sub: 'UR 유닛·서포터 보유를 추적\n초상화를 탭하면 미보유 → 한계돌파 0 → 최대 한계돌파（얼티밋: 형태 ID, LB 없음）\n유닛을 보유하면 해당 캐릭터도 커버됩니다',
      disclaimer: '본 사이트는 인게임 계정을 읽지 않습니다\n반다이 남코 ID（BNID）자동 동기화는 지원하지 않습니다\n공식 이용약관에 위배됩니다\n유닛·서포터를 여기서 직접 추가하세요\n공유 코드를 만들어 컬렉션으로 저장하세요\n계정 정보를 제3자 사이트와 공유하지 마세요',
      disclaimer_label: '면책',
      lang: '언어',
      support_alipay: 'AlipayHK로 후원',
      support_kofi: 'Ko-fi로 후원',
      alipay_modal_title: 'AlipayHK',
      alipay_modal_hint: 'AlipayHK로 QR을 스캔해 HK$50.00을 결제하세요.',
      alipay_close: '닫기',
      units: '유닛',
      supporters: '서포터',
      role_all: '전체',
      role_attack: '공격형',
      role_support: '지원형',
      role_durability: '내구형',
      search_ph: '이름 또는 ID로 검색…',
      paste_ids: 'ID 붙여넣기',
      paste_title: 'ID 붙여넣기',
      paste_blurb: '유닛/서포터 ID를 붙여넣으세요（쉼표·공백·줄바꿈）. 이 탭의 일치 카드를 보유로 표시합니다.',
      paste_lb_label: '설정',
      paste_apply: '적용',
      paste_cancel: '취소',
      paste_ok: '{n}건 설정 · 없음 {miss}',
      paste_none: '이 탭에 일치하는 ID가 없습니다.',
      mark_hint: '탭: LB 전환 · 길게 누르기/Shift+클릭: 최대 LB · Alt+클릭: 해제 · ID 붙여넣기로 일괄',
      select_lb0: '전체 선택（LB0）',
      select_max: '전체 선택（최대 LB）',
      select_limited: '기간 한정 전체 선택（LB0）',
      reset_all: '전체 초기화',
      save_image: '이미지로 저장',
      save_image_choose: '스타일 선택',
      save_image_regular: '일반',
      save_image_15: '1.5',
      share_x: '{x}에 공유',
      share_code: '컬렉션 저장',
      share_code_hint: '저장한 뒤 이름을 붙이세요. 팀 빌더 동기화와 최대 전투력은 그 저장 슬롯을 사용합니다.',
      share_code_ph: '불러올 코드 붙여넣기',
      copy_share_code: '컬렉션 저장',
      import_share_code: '불러오기',
      share_code_copied: '코드를 준비했습니다 — 이름을 붙여 슬롯에 저장（팀 빌더 동기화 / 최대 전투력에 필요）.',
      share_code_fail: '공유 코드를 만들지 못했습니다.\n{err}',
      share_import_ok: '{n}건을 가져왔습니다 — 팀 빌더 동기화／최대 전투력용으로 슬롯에 저장하세요.',
      share_import_fail: '유효하지 않거나 알 수 없는 공유 코드입니다.',
      share_import_confirm: '이 브라우저의 컬렉션 진행도를 가져온 코드로 바꿀까요?',
      share_save_name: '이 컬렉션 이름',
      share_save_slot: '슬롯에 저장',
      share_save_confirm: '저장',
      share_save_skip: '나중에',
      share_save_ok: '“{name}”을 슬롯 {i}에 저장 · 코드 {code}',
      share_save_need_name: '저장하려면 컬렉션 이름을 입력하세요.',
      share_save_overwrite_confirm:
        '슬롯 “{name}”에 이미 {old}건이 있습니다. 현재 {neu}건으로 바꿀까요?',
      slot_empty: '비어 있음',
      slot_label: '{i}. {name}',
      username: '플레이어 이름',
      username_ph: '인게임 이름',
      share_need_name: 'X 공유에 포함할 플레이어 이름을 입력하세요.',
      share_paste_hint: '이미지를 복사했습니다 — X 포스트에 붙여넣으세요（Ctrl+V / ⌘V）.',
      share_attach_hint: '이미지를 다운로드했습니다 — X 포스트에 첨부하세요.',
      share_done: '공유했습니다.',
      share_fail: '공유하지 못했습니다.\n{err}',
      share_cancel: '공유를 취소했습니다.',
      possession: '보유율',
      ult_incl: 'ULT 포함',
      ult_excl: 'ULT 제외',
      ult_toggle_aria: '보유율에 얼티밋 유닛 포함',
      ult_alt_off: 'Alt off',
      ult_alt_50: 'Alt 50',
      ult_alt_100: 'Alt 100',
      ult_alt_cycle_aria: 'ULT Alteration (off / 50 / 100)',
      complete: 'COMPLETE',
      complete_max: '최대 한계돌파',
      owned: '보유',
      max_lb: '최대 한계돌파',
      report_max_lb: '최대 한계돌파',
      lb_progress: '한계돌파',
      role_owned: '{role}',
      limited: '기간 한정',
      skill_hp: 'HP 회복',
      skill_en: 'EN 회복',
      skill_hybrid: '하이브리드',
      loading: 'UR 목록 로딩 중…',
      load_fail: '목록을 불러오지 못했습니다 — Flask가 실행 중인가요? ({err})',
      loaded: '유닛 {units} · 서포터 {supporters} 로드됨',
      showing: '표시 {n} / {total} UR {type} · 탭으로 LB 전환',
      no_match: '이 필터에 맞는 항목이 없습니다.',
      reset_confirm: '이 기기의 모든 {type} 보유를 초기화할까요?',
      generating: '생성 중…',
      save_fail: '이미지를 만들지 못했습니다.\n{err}',
      preview_msg: '다운로드가 시작되지 않으면 길게 누르기（모바일）또는 이미지를 우클릭해 저장하세요.',
      download: '다운로드',
      close: '닫기',
      foot: 'UR 유닛. 보유율의 ULT를 눌러 얼티밋 포함/제외를 전환. 얼티밋은 형태 ID를 순환（한계돌파 아님）. 변형 교체는 제외. 진행도는 이 브라우저에만 저장됩니다.',
      report_title: '컬렉션 리포트',
      brand_line: 'GGEN ETERNAL DATABASE  ·  SD Gundam G Generation',
      owned_line: '보유 {owned} / {total} · 한계돌파 {lb} / {lbMax}',
      share_body: 'GGEN ETERNAL DATABASE — 컬렉션 리포트\n· UR 유닛 {u_pct}% ({u_owned}/{u_total}) · LB {u_lb}/{u_lbMax}\n· UR 서포터 {s_pct}% ({s_owned}/{s_total}) · LB {s_lb}/{s_lbMax}\n내 컬렉션을 추적하고 익명 센서스에 참여하세요:\n{url}\n#GundamEternal #ジージェネエターナル',
      share_body_named: 'GGEN ETERNAL DATABASE — 컬렉션 리포트\n{name}\n· UR 유닛 {u_pct}% ({u_owned}/{u_total}) · LB {u_lb}/{u_lbMax}\n· UR 서포터 {s_pct}% ({s_owned}/{s_total}) · LB {s_lb}/{s_lbMax}\n내 컬렉션을 추적하고 익명 센서스에 참여하세요:\n{url}\n#GundamEternal #ジージェネエターナル',
      noun_units: '유닛',
      noun_supporters: '서포터',
      unowned: '미보유',
      census_title: '커뮤니티 센서스',
      census_blurb: '익명 커뮤니티 통계. 고유 표시 이름을 선택하세요. 그래프에 이름은 표시되지 않습니다. 이미지 저장·X 공유·공유 코드 생성 시에도 센서스가 갱신됩니다.',
      census_optin: '',
      census_submit: '센서스 제출 / 갱신',
      census_hist_title: '플레이어 컬렉션 깊이',
      census_own_title: '가장 많이 모인 {type}',
      census_hist_hint: '각 막대 = 보유율%（보유÷카탈로그）가 해당 구간에 있는 플레이어 수 — 보유율 게이지와 동일. 유닛·서포터는 각각 차트（탭 전환）.',
      census_own_hint: '적게 모인 순 → 많이 모인 순（왼→오）. 높이 = 센서스 총 보유 포인트（미보유=0 · 최대 LB=4）. 막대 호버（모바일은 탭）로 상세.',
      census_own_tip: '{pts} pt · {owned}명 보유 · 평균 {avg} / 4',
      census_y_owned: 'Pt',
      census_need_optin: '',
      census_need_name: '먼저 고유 표시 이름을 입력하세요.',
      census_ok: '“{name}”으로 센서스 저장 · 스냅샷 {n}건.',
      census_updated: '“{name}” 센서스 갱신 · 스냅샷 {n}건.',
      census_name_taken: '이미 쓰인 표시 이름입니다. 다른 이름을 고르세요.',
      census_fail: '센서스 제출 실패.\n{err}',
      census_empty: '아직 센서스 스냅샷이 없습니다 — 첫 참여자가 되어 주세요.',
      census_meta: '익명 스냅샷 {n}건 · 보드: {board}',
      census_loading: '센서스 로딩 중…',
      saves_title: '저장된 컬렉션',
      save_slot_ph: '컬렉션 이름',
      save_slot: '저장',
      load_slot: '불러오기',
      clear_slot: '비우기',
      save_slot_ok: '“{name}”을 저장했습니다.',
      load_slot_ok: '“{name}”을 불러왔습니다（{n}건）.',
      load_slot_empty: '그 슬롯은 비어 있습니다.',
      load_slot_confirm: '현재 브라우저 컬렉션을 “{name}”으로 바꿀까요?',
      clear_slot_ok: '슬롯 {i}을 비웠습니다.',
      default_save_name: '컬렉션 {i}',
      maxcp_shortcut: '최대 CP',
      maxcp_shortcut_tip: '이 저장된 컬렉션으로 팀 빌더를 열고 최대 CP 스쿼드를 확인합니다',
      maxcp_ask: '최대 CP 스쿼드를 확인할까요?',
      maxcp_ask_body: 'CP 50만에 도달하면 미션에서 다이아 100개를 받을 수 있고, 더 높은 프로필 업적에도 닿을 수 있습니다.',
      maxcp_ask_yes: '예',
      maxcp_ask_no: '나중에',
      special_design: '특별 디자인',
      classic: '클래식',
      nav_section: '섹션',
      nav_char: '캐릭터',
      nav_unit: '유닛',
      nav_supporter: '서포터',
      nav_ranking: '랭킹',
      nav_mod: '옵션 파츠',
      nav_stage: '스테이지',
      nav_master_league: '마스터 리그',
      nav_calc: '대미지 시뮬레이터',
      nav_tb: '팀 빌더',
      nav_latest: '최신 등장',
      nav_banner: '유닛 보급',
      nav_investment: '투자 우선도',
      nav_collections: '컬렉션',
      nav_game_news: '게임 뉴스'
    },

  };

  var IMAGE_CDN = (function () {
    var e = String(window.__GGEN_IMAGE_CDN__ || '').replace(/\/+$/, '');
    if (!e) return '';
    var n = e.toLowerCase();
    if (n.indexOf('file:') === 0 || /^[a-zA-Z]:[\\/]/.test(e) || e.indexOf('\\\\') === 0) return '';
    return e;
  })();
  var USE_CDN = window.__GGEN_GAME_IMAGES_USE_CDN__ !== false && !!IMAGE_CDN;

  function loadIncludeUlt() {
    try {
      var v = localStorage.getItem(INCLUDE_ULT_KEY);
      if (v === '0' || v === 'false') return false;
      if (v === '1' || v === 'true') return true;
    } catch (e) {}
    return true; /* default: include ULT (prior HUD behavior) */
  }

  var state = {
    lang: (function () {
      try {
        return (
          localStorage.getItem('ggen_collections_lang') ||
          localStorage.getItem(LANG_STORAGE_KEY) ||
          'EN'
        );
      } catch (e) {
        return 'EN';
      }
    })(),
    type: 'units',
    role: 'ALL',
    q: '',
    includeUlt: loadIncludeUlt(),
    catalog: { units: [], supporters: [] },
    owned: loadOwned(),
    busy: false,
    pendingShare: null
  };

  function persistIncludeUlt() {
    try {
      localStorage.setItem(INCLUDE_ULT_KEY, state.includeUlt ? '1' : '0');
    } catch (e) {}
  }

  function normLang(lc) {
    lc = String(lc || 'EN').toUpperCase();
    if (lc === 'JP') lc = 'JA';
    if (lc === 'HR') lc = 'KR';
    return COL_T[lc] ? lc : 'EN';
  }

  function t(key, vars) {
    var pack = COL_T[normLang(state.lang)] || COL_T.EN;
    var s = pack[key];
    if (s == null) s = COL_T.EN[key] || key;
    if (vars) {
      Object.keys(vars).forEach(function (k) {
        s = String(s).split('{' + k + '}').join(String(vars[k]));
      });
    }
    return s;
  }

  function roleLabel(rid) {
    if (rid === '1') return t('role_attack');
    if (rid === '2') return t('role_durability');
    if (rid === '3') return t('role_support');
    return '';
  }

  function imgUrl(path) {
    if (!path) return '';
    var p = String(path);
    if (/^https?:\/\//i.test(p)) return p;
    if (p.indexOf('/static/images/') === 0 && USE_CDN) {
      return IMAGE_CDN.replace(/\/$/, '') + '/images/' + p.slice('/static/images/'.length);
    }
    return p;
  }

  var LIMITED_UR_LABEL_BASE = '/static/images/UI/UI_Gasha_Label_UR_Base.webp';

  function limitedUrBadgeHtml(label, size) {
    var lbl = String(label || '');
    var sz = size || 'tile';
    var src = imgUrl(LIMITED_UR_LABEL_BASE);
    return (
      '<span class="limited-ur-badge limited-ur-badge--' +
      esc(sz) +
      '" role="img" aria-label="' +
      esc(lbl) +
      '">' +
      '<img class="limited-ur-badge-base" src="' +
      esc(src) +
      '" alt="" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">' +
      '<span class="limited-ur-badge-text">' +
      esc(lbl) +
      '</span></span>'
    );
  }

  function loadOwned() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { units: {}, supporters: {}, ult_alt: {} };
      var o = JSON.parse(raw);
      return {
        units: o.units || {},
        supporters: o.supporters || {},
        ult_alt: o.ult_alt && typeof o.ult_alt === 'object' ? o.ult_alt : {}
      };
    } catch (_) {
      return { units: {}, supporters: {}, ult_alt: {} };
    }
  }

  function saveOwned() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.owned));
    } catch (_) {}
    refreshCollectionsCensusNotice();
  }

  function refreshCollectionsCensusNotice() {
    try {
      if (window.GgenContentNotices && typeof GgenContentNotices.updateCollectionsCensusNotice === 'function') {
        GgenContentNotices.updateCollectionsCensusNotice();
      }
    } catch (_) {}
  }

  function markCollectionsCensusSubmittedLocal() {
    try {
      if (window.GgenContentNotices && typeof GgenContentNotices.markCollectionsCensusSubmitted === 'function') {
        GgenContentNotices.markCollectionsCensusSubmitted();
        return;
      }
    } catch (_) {}
    try {
      localStorage.setItem('ggen_collections_census_submitted', '1');
    } catch (_) {}
  }

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function getLb(id) {
    var bag = state.owned[state.type] || {};
    var v = bag[String(id)];
    if (v === undefined || v === null || v === '') return -1;
    var n = parseInt(v, 10);
    if (Number.isNaN(n)) return -1;
    return Math.max(-1, Math.min(MAX_LB, n));
  }

  function setLb(id, lb) {
    var bag = state.owned[state.type] || (state.owned[state.type] = {});
    var key = String(id);
    if (lb < 0) delete bag[key];
    else bag[key] = lb;
    saveOwned();
  }

  function cycleLb(id) {
    var cur = getLb(id);
    var next = cur >= MAX_LB ? -1 : cur + 1;
    setLb(id, next);
  }

  function isUltRow(row) {
    return !!(row && row.is_ultimate && Array.isArray(row.ult_variants) && row.ult_variants.length);
  }

  function ultVariantIds(row) {
    if (!isUltRow(row)) return [];
    return row.ult_variants.map(function (v) {
      return String((v && v.id) || v || '');
    }).filter(Boolean);
  }

  function getUltOwnedId(row) {
    var ids = ultVariantIds(row);
    var i;
    for (i = 0; i < ids.length; i++) {
      if (getLb(ids[i]) >= 0) return ids[i];
    }
    return null;
  }

  function variantHasUltAlteration(row, variantId) {
    if (!row || !variantId) return false;
    var sid = String(variantId);
    var vars = row.ult_variants || [];
    var i;
    for (i = 0; i < vars.length; i++) {
      if (String(vars[i].id) === sid) return !!vars[i].has_ult_alteration;
    }
    return !!row.has_ult_alteration;
  }

  function rowHasUltAlteration(row) {
    if (!isUltRow(row)) return false;
    var oid = getUltOwnedId(row);
    if (oid) return variantHasUltAlteration(row, oid);
    return !!row.has_ult_alteration;
  }

  function setUltOwnedId(row, selectedId) {
    var ids = ultVariantIds(row);
    var sel = selectedId ? String(selectedId) : '';
    if (!state.owned.ult_alt) state.owned.ult_alt = {};
    ids.forEach(function (id) {
      setLb(id, sel && id === sel ? 0 : -1);
      if (!(sel && id === sel)) delete state.owned.ult_alt[String(id)];
    });
    if (sel && variantHasUltAlteration(row, sel)) {
      /* MLS-like: new own defaults to Alt 100; keep prior if already set (incl. off as explicit 0). */
      if (!(String(sel) in state.owned.ult_alt)) state.owned.ult_alt[sel] = 100;
    } else if (sel) {
      delete state.owned.ult_alt[sel];
    }
    saveOwned();
  }

  function normUltAltLv(v) {
    var n = parseInt(v, 10);
    if (n >= 100) return 100;
    if (n >= 50) return 50;
    return 0;
  }

  function getUltAltLv(unitId) {
    var bag = state.owned.ult_alt || {};
    var key = String(unitId);
    if (!(key in bag)) return 0;
    return normUltAltLv(bag[key]);
  }

  function setUltAltLv(unitId, lv) {
    if (!state.owned.ult_alt) state.owned.ult_alt = {};
    var key = String(unitId);
    var n = normUltAltLv(lv);
    /* Persist 0 explicitly so “Alt off” survives vs missing → default 100 on own. */
    state.owned.ult_alt[key] = n;
    saveOwned();
  }

  function clearUltAlt(unitId) {
    if (!state.owned.ult_alt) return;
    delete state.owned.ult_alt[String(unitId)];
  }

  function cycleUltAlt(row) {
    var oid = getUltOwnedId(row);
    if (!oid || !variantHasUltAlteration(row, oid)) return;
    var cur = getUltAltLv(oid);
    /* off → 50 → 100 → off (MLS) */
    if (cur < 50) setUltAltLv(oid, 50);
    else if (cur < 100) setUltAltLv(oid, 100);
    else setUltAltLv(oid, 0);
  }

  function cycleUlt(row) {
    var ids = ultVariantIds(row);
    if (!ids.length) return;
    var cur = getUltOwnedId(row);
    var keepAlt = cur && variantHasUltAlteration(row, cur) ? getUltAltLv(cur) : null;
    var idx = cur ? ids.indexOf(cur) : -1;
    var next = idx + 1;
    if (next >= ids.length) {
      setUltOwnedId(row, null);
      return;
    }
    setUltOwnedId(row, ids[next]);
    if (keepAlt != null && variantHasUltAlteration(row, ids[next])) setUltAltLv(ids[next], keepAlt);
  }

  /** Possession / LB UI state — ULT has no Limit Break stars; Alt off/50/100 when MD allows. */
  function rowState(row) {
    if (isUltRow(row)) {
      var oid = getUltOwnedId(row);
      var canAlt = !!(oid && variantHasUltAlteration(row, oid));
      var alt = canAlt ? getUltAltLv(oid) : 0;
      return {
        owned: !!oid,
        lb: oid ? 0 : -1,
        ultId: oid,
        skipLb: true,
        ultAlt: alt,
        hasUltAlt: canAlt
      };
    }
    var lb = getLb(row && row.id);
    return { owned: lb >= 0, lb: lb, ultId: null, skipLb: false, ultAlt: 0, hasUltAlt: false };
  }

  function rowDisplayMedia(row) {
    if (!isUltRow(row)) return { thum: row.thum || '', art: row.art || '' };
    var oid = getUltOwnedId(row);
    var vars = row.ult_variants || [];
    var pick = null;
    var i;
    if (oid) {
      for (i = 0; i < vars.length; i++) {
        if (String(vars[i].id) === oid) {
          pick = vars[i];
          break;
        }
      }
    }
    if (!pick) pick = vars[0] || {};
    return { thum: pick.thum || row.thum || '', art: pick.art || row.art || '' };
  }

  function ultAltLabel(lv) {
    if (lv >= 100) return t('ult_alt_100');
    if (lv >= 50) return t('ult_alt_50');
    return t('ult_alt_off');
  }

  function rowTitleExtra(row, st) {
    if (isUltRow(row)) {
      if (!st.owned) return t('unowned');
      if (st.hasUltAlt) return String(st.ultId || '') + ' · ' + ultAltLabel(st.ultAlt);
      return String(st.ultId || '');
    }
    return lbTitle(st.lb);
  }

  function ultAltBadgeHtml(st) {
    if (!st || !st.owned || !st.skipLb || !st.hasUltAlt) return '';
    var lbl = ultAltLabel(st.ultAlt);
    var offCls = st.ultAlt < 50 ? ' is-off' : '';
    /* Separate row under thumb (not overlaid) — easy to see / tap without nesting controls in the card button paint. */
    return (
      '<span class="col-ult-alt' +
      offCls +
      '" data-ult-alt="1" title="' +
      esc(t('ult_alt_cycle_aria')) +
      '" aria-label="' +
      esc(t('ult_alt_cycle_aria') + ' — ' + lbl) +
      '">' +
      esc(lbl) +
      '</span>'
    );
  }

  function findRowByCardId(id) {
    var sid = String(id || '');
    var list = activeList();
    var i;
    for (i = 0; i < list.length; i++) {
      if (String(list[i].id) === sid) return list[i];
    }
    return null;
  }

  function activeList() {
    return state.catalog[state.type] || [];
  }

  /** Rows used for Possession % / HUD stats / share head (optional ULT exclude on units). */
  function statsRows() {
    var rows = activeList();
    if (state.type !== 'units' || state.includeUlt) return rows;
    return rows.filter(function (row) {
      return !isUltRow(row);
    });
  }

  function unitStatsRows() {
    var rows = state.catalog.units || [];
    if (state.includeUlt) return rows;
    return rows.filter(function (row) {
      return !isUltRow(row);
    });
  }

  function filteredList() {
    var q = String(state.q || '').trim().toLowerCase();
    /* Same pool as possession % — ULT excluded from the grid when chip is off. */
    return statsRows().filter(function (row) {
      if (state.type !== 'supporters' && state.role !== 'ALL') {
        if (String(row.role_id || '') !== String(state.role)) return false;
      }
      if (!q) return true;
      var hay = (String(row.name || '') + ' ' + String(row.id || '')).toLowerCase();
      return hay.indexOf(q) >= 0;
    });
  }

  function computeStats(rows) {
    var total = rows.length;
    var owned = 0;
    var maxed = 0;
    var limTotal = 0;
    var limOwned = 0;
    var lbSum = 0;
    var lbEligible = 0;
    var byRole = { '1': { t: 0, o: 0, m: 0 }, '2': { t: 0, o: 0, m: 0 }, '3': { t: 0, o: 0, m: 0 } };
    var bySkill = {
      hp: { t: 0, o: 0, m: 0 },
      en: { t: 0, o: 0, m: 0 },
      hybrid: { t: 0, o: 0, m: 0 }
    };
    rows.forEach(function (row) {
      var st = rowState(row);
      var isOwned = st.owned;
      if (isOwned) owned++;
      if (!st.skipLb) {
        lbEligible++;
        if (isOwned) lbSum += st.lb;
        if (st.lb >= MAX_LB) maxed++;
      }
      if (row.is_limited_time) {
        limTotal++;
        if (isOwned) limOwned++;
      }
      var rid = String(row.role_id || '');
      if (byRole[rid]) {
        byRole[rid].t++;
        if (isOwned) byRole[rid].o++;
        if (!st.skipLb && st.lb >= MAX_LB) byRole[rid].m++;
      }
      var sk = String(row.skill_kind || '');
      if (bySkill[sk]) {
        bySkill[sk].t++;
        if (isOwned) bySkill[sk].o++;
        if (!st.skipLb && st.lb >= MAX_LB) bySkill[sk].m++;
      }
    });
    var pct = total ? Math.round((owned / total) * 1000) / 10 : 0;
    var lbMax = lbEligible * MAX_LB;
    return {
      total: total,
      owned: owned,
      maxed: maxed,
      limTotal: limTotal,
      limOwned: limOwned,
      byRole: byRole,
      bySkill: bySkill,
      pct: pct,
      lbTotal: lbSum,
      lbMax: lbMax,
      lbEligible: lbEligible
    };
  }

  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) el.textContent = text;
  }

  var NAV_TAB_HREF = {
    '/c': 'nav_char',
    '/u': 'nav_unit',
    '/s': 'nav_supporter',
    '/rk': 'nav_ranking',
    '/op': 'nav_mod',
    '/st': 'nav_stage',
    '/ml': 'nav_master_league',
    '/cal': 'nav_calc',
    '/tb': 'nav_tb',
    '/new': 'nav_latest',
    '/tl': 'nav_banner',
    '/ip': 'nav_investment',
    '/collections': 'nav_collections',
    '/game-news': 'nav_game_news'
  };
  var NAV_TAB_ID = {
    navCharTab: 'nav_char',
    navUnitTab: 'nav_unit',
    navSuppTab: 'nav_supporter',
    navRankingTab: 'nav_ranking',
    navModTab: 'nav_mod',
    navStageTab: 'nav_stage',
    navMasterLeagueTab: 'nav_master_league',
    navCalcTab: 'nav_calc',
    navTbTab: 'nav_tb',
    navLatestTab: 'nav_latest',
    navBannerTimelineTab: 'nav_banner',
    navInvestmentTab: 'nav_investment',
    navCollectionsTab: 'nav_collections',
    navGameNewsTab: 'nav_game_news'
  };

  function applyNavTabLabels() {
    document.querySelectorAll('#navTabs .nav-tab').forEach(function (el) {
      var key = NAV_TAB_ID[el.id];
      if (!key) {
        var path = String(el.getAttribute('href') || '')
          .split('?')[0]
          .replace(/\/+$/, '');
        key = NAV_TAB_HREF[path];
      }
      if (!key) return;
      var lab = el.querySelector('.nav-tab-label');
      if (lab) lab.textContent = t(key);
    });
    var tabs = document.getElementById('navTabs');
    if (tabs) tabs.setAttribute('aria-label', t('nav_section'));
  }

  /* Official X logo path (X Corp brand mark; viewBox 0 0 24 24). */
  var X_LOGO_SVG =
    '<svg class="collections-x-logo" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" focusable="false">' +
    '<path fill="currentColor" d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>' +
    '</svg>';

  function shareXAriaLabel() {
    return String(t('share_x') || '').replace(/\{x\}/g, 'X');
  }

  function shareXLabelHtml() {
    var raw = String(t('share_x') || '');
    var parts = raw.split('{x}');
    if (parts.length === 1) return esc(raw);
    var html = '';
    for (var i = 0; i < parts.length; i++) {
      html += esc(parts[i]);
      if (i < parts.length - 1) html += X_LOGO_SVG;
    }
    return html;
  }

  function applyShareXBtnLabel(btn) {
    var el = btn || document.getElementById('colShareX');
    if (!el) return;
    el.innerHTML = shareXLabelHtml();
    el.setAttribute('aria-label', shareXAriaLabel());
  }


  function _ggenImeComposing(ev) {
    /* 速成/倉頡 may omit isComposing; also honor keyCode 229 and composition inputTypes.
       Sticky data-ggen-ime alone must not block — mobile often skips compositionend. */
    if (!ev) return false;
    if (ev.isComposing || ev.keyCode === 229 || ev.which === 229 || ev.key === 'Process') return true;
    var typ = String(ev.inputType || '');
    if (typ === 'insertCompositionText' || typ === 'deleteCompositionText') return true;
    var el = ev.target;
    if (el && el._ggenIme229 && typ !== 'insertFromComposition' && typ !== 'deleteByComposition') return true;
    return false;
  }
  function _ggenBindImeSafeInput(el, onCommit) {
    if (!el || el._ggenImeBound) return;
    el._ggenImeBound = 1;
    function mark(on) {
      el._ggenImeSession = on ? 1 : 0;
      if (!on) el._ggenIme229 = 0;
      try {
        if (on) el.setAttribute('data-ggen-ime', '1');
        else el.removeAttribute('data-ggen-ime');
      } catch (_) {}
    }
    function scheduleCommit(ev) {
      if (el._ggenImeCommitTimer) clearTimeout(el._ggenImeCommitTimer);
      el._ggenImeCommitTimer = setTimeout(function () {
        el._ggenImeCommitTimer = 0;
        if (el._ggenImeSession || el._ggenIme229) return;
        onCommit(ev);
      }, 0);
    }
    el.addEventListener('keydown', function (ev) {
      if (ev.isComposing || ev.keyCode === 229 || ev.which === 229 || ev.key === 'Process') {
        if (el._ggenImeCommitTimer) {
          clearTimeout(el._ggenImeCommitTimer);
          el._ggenImeCommitTimer = 0;
        }
        el._ggenIme229 = 1;
        mark(true);
      }
    });
    el.addEventListener('compositionstart', function () {
      if (el._ggenImeCommitTimer) {
        clearTimeout(el._ggenImeCommitTimer);
        el._ggenImeCommitTimer = 0;
      }
      el._ggenIme229 = 1;
      mark(true);
    });
    el.addEventListener('compositionend', function (ev) {
      mark(false);
      scheduleCommit(ev);
    });
    el.addEventListener('input', function (ev) {
      if (_ggenImeComposing(ev)) return;
      mark(false);
      onCommit(ev);
    });
  }

  function applyUiLang() {
    state.lang = normLang(state.lang);
    document.documentElement.setAttribute('data-ui-lang', state.lang);
    document.documentElement.lang =
      state.lang === 'JA' ? 'ja' : state.lang === 'TW' ? 'zh-Hant-TW' : state.lang === 'HK' ? 'zh-Hant-HK' : state.lang === 'KR' ? 'ko' : 'en';
    try {
      if (typeof window.__ggenInjectBrandFonts === 'function') window.__ggenInjectBrandFonts();
    } catch (e) {}
    document.title = t('page_title');
    applyNavTabLabels();
    setText('colEyebrow', t('eyebrow'));
    setText('colTitle', t('title'));
    setText('colSub', t('sub'));
    setText('colDisclaimerTitle', t('disclaimer_label'));
    setText('colDisclaimer', t('disclaimer'));
    setText('alipayhkHeaderLabel', t('support_alipay'));
    setText('kofiHeaderLabel', t('support_kofi'));
    setText('alipayhkModalTitle', t('alipay_modal_title'));
    setText('alipayhkModalHint', t('alipay_modal_hint'));
    var alipayClose = document.getElementById('alipayhkModalCloseBtn');
    if (alipayClose) alipayClose.setAttribute('aria-label', t('alipay_close'));
    var alipayBtn = document.getElementById('alipayhkHeaderBtn');
    if (alipayBtn) alipayBtn.setAttribute('aria-label', t('support_alipay'));
    var kofiLink = document.getElementById('kofiHeaderLink');
    if (kofiLink) kofiLink.setAttribute('aria-label', t('support_kofi'));
    setText('colTabUnitsLbl', t('units'));
    setText('colTabSupportersLbl', t('supporters'));
    var unitTab = document.getElementById('colTabUnits');
    var suppTab = document.getElementById('colTabSupporters');
    if (unitTab) unitTab.setAttribute('aria-label', t('units'));
    if (suppTab) suppTab.setAttribute('aria-label', t('supporters'));
    var allBtn = document.querySelector('#colRoleTabs button[data-role="ALL"]');
    if (allBtn) {
      allBtn.textContent = t('role_all');
      allBtn.title = t('role_all');
      allBtn.setAttribute('aria-label', t('role_all'));
    }
    [
      ['1', 'role_attack'],
      ['3', 'role_support'],
      ['2', 'role_durability']
    ].forEach(function (pair) {
      var btn = document.querySelector('#colRoleTabs button[data-role="' + pair[0] + '"]');
      if (!btn) return;
      var lab = t(pair[1]);
      btn.title = lab;
      btn.setAttribute('aria-label', lab);
    });

    var search = document.getElementById('colSearch');
    if (search) search.placeholder = t('search_ph');
    setText('colPasteIds', t('paste_ids'));
    setText('colOwnVisible', t('select_lb0'));
    setText('colMaxVisible', t('select_max'));
    setText('colSelectLimited', t('select_limited'));
    setText('colMarkHint', t('mark_hint'));
    setText('colPasteTitle', t('paste_title'));
    setText('colPasteBlurb', t('paste_blurb'));
    setText('colPasteLbLabel', t('paste_lb_label'));
    setText('colPasteApply', t('paste_apply'));
    setText('colPasteCancel', t('paste_cancel'));
    setText('colClearAll', t('reset_all'));
    setText('colSaveImage', t('save_image'));
    setText('colSaveRegularLbl', t('save_image_regular'));
    var save15Lbl = document.getElementById('colSave15Lbl');
    if (save15Lbl) {
      save15Lbl.textContent = '';
      save15Lbl.hidden = true;
    }
    var save15Btn = document.getElementById('colSave15');
    if (save15Btn) save15Btn.setAttribute('aria-label', t('special_design'));
    var save15Badge = document.getElementById('colSave15Badge');
    if (save15Badge) {
      save15Badge.src = imgUrl('/static/images/UI/4edfa4b3577f.webp');
      save15Badge.alt = t('special_design');
    }
    var saveFan = document.getElementById('colSaveFan');
    if (saveFan && saveFan.classList.contains('is-open')) {
      setText('colSaveImage', t('save_image_choose'));
    }
    applyShareXBtnLabel();
    setText('colUsernameLabel', t('username'));
    setText('colShareCodeLabel', t('share_code'));
    setText('colShareCodeHint', t('share_code_hint'));
    setText('colCopyShareCode', t('copy_share_code'));
    setText('colImportShareCode', t('import_share_code'));
    setText('colCensusTitle', t('census_title'));
    setText('colCensusBlurb', t('census_blurb'));
    setText('colCensusSubmit', t('census_submit'));
    setText('colCensusHistTitle', t('census_hist_title'));
    setText('colCensusOwnTitle', t('census_own_title', { type: typeTitle() }));
    setText('colCensusHistHint', t('census_hist_hint'));
    setText('colCensusOwnHint', t('census_own_hint'));
    setText('colSavesTitle', t('saves_title'));
    setText('colShareSaveNameLbl', t('share_save_name'));
    setText('colShareSaveSlotLbl', t('share_save_slot'));
    setText('colShareSaveConfirm', t('share_save_confirm'));
    setText('colShareSaveSkip', t('share_save_skip'));
    syncMaxCpAskUi();
    var shareSaveName = document.getElementById('colShareSaveName');
    if (shareSaveName) shareSaveName.placeholder = t('save_slot_ph');
    renderSaveSlots();
    refreshShareSaveSlotOptions();
    var codeInput = document.getElementById('colShareCode');
    if (codeInput) {
      codeInput.placeholder = t('share_code_ph');
      codeInput.setAttribute('aria-label', t('share_code'));
    }
    var nameInput = document.getElementById('colUsername');
    if (nameInput) {
      nameInput.placeholder = t('username_ph');
      nameInput.setAttribute('aria-label', t('username'));
      if (!nameInput.value) nameInput.value = loadUsername();
    }
    syncLangUi();
    setText('colDownloadLink', t('download'));
    setText('colClosePreview', t('close'));
    setText('colFoot', t('foot'));
    var prevMsg = document.getElementById('colPreviewMsg');
    if (prevMsg) prevMsg.textContent = t('preview_msg');
    syncSpecialDesignIcon();
    syncUltChipUi();
  }

  function syncUltChipEl(chip, txt, ic) {
    if (!chip) return;
    var show = state.type === 'units';
    chip.hidden = !show;
    if (!show) return;
    var on = !!state.includeUlt;
    chip.classList.toggle('is-on', on);
    chip.classList.toggle('is-off', !on);
    chip.setAttribute('aria-pressed', on ? 'true' : 'false');
    chip.title = t('ult_toggle_aria');
    chip.setAttribute('aria-label', t('ult_toggle_aria') + ' — ' + (on ? t('ult_incl') : t('ult_excl')));
    if (txt) txt.textContent = on ? t('ult_incl') : t('ult_excl');
    if (ic) {
      ic.src = imgUrl(ULT_ICON);
      ic.alt = 'ULT';
    }
  }

  function syncUltChipUi() {
    syncUltChipEl(
      document.getElementById('colUltChip'),
      document.getElementById('colUltChipTxt'),
      document.getElementById('colUltChipIc')
    );
    syncUltChipEl(
      document.getElementById('colUltChipSticky'),
      document.getElementById('colUltChipStickyTxt'),
      document.getElementById('colUltChipStickyIc')
    );
    var gauge = document.getElementById('colGauge');
    if (gauge) gauge.setAttribute('data-ult', state.includeUlt ? 'incl' : 'excl');
  }

  function stickyStatChipHtml(k, num, den, mod) {
    var n = Number(num) || 0;
    var d = Number(den) || 0;
    return (
      '<div class="collections-pct-sticky-chip' +
      (mod ? ' ' + mod : '') +
      '"><span class="collections-pct-sticky-chip-k">' +
      esc(k) +
      '</span><span class="collections-pct-sticky-chip-v">' +
      n +
      '<em>/' +
      d +
      '</em></span></div>'
    );
  }

  function syncPctSticky(st) {
    var val = document.getElementById('colPctStickyVal');
    var label = document.getElementById('colPctStickyLabel');
    var badge = document.getElementById('colPctStickyBadge');
    var statsEl = document.getElementById('colPctStickyStats');
    if (val) {
      var n = st && st.pct != null ? Math.round(Number(st.pct)) : 0;
      if (!Number.isFinite(n)) n = 0;
      val.textContent = n + '%';
    }
    if (label) label.textContent = t('possession') + ' · ' + typeTitle();
    if (badge) {
      if (!st) {
        badge.hidden = true;
      } else {
        var complete = st.total > 0 && st.owned >= st.total;
        var perfect = complete && st.maxed >= (st.lbEligible || 0);
        badge.hidden = !complete;
        badge.textContent = perfect ? t('complete_max') : t('complete');
        badge.classList.toggle('is-perfect', perfect);
        document.body.classList.toggle('collections-perfect', !!perfect);
      }
    }
    if (statsEl && st) {
      var html = '';
      html += stickyStatChipHtml(t('owned'), st.owned, st.total, 'is-accent');
      html += stickyStatChipHtml(t('max_lb'), st.maxed, st.total, 'is-gold');
      html += stickyStatChipHtml(t('lb_progress'), st.lbTotal, st.lbMax, 'is-lb');
      if (st.limTotal > 0) {
        html += stickyStatChipHtml(t('limited'), st.limOwned, st.limTotal, 'is-orange');
      }
      if (state.type !== 'supporters') {
        var byRole = st.byRole || {};
        ['1', '3', '2'].forEach(function (rid) {
          var b = byRole[rid] || { t: 0, o: 0, m: 0 };
          if (!b.t) return;
          html += stickyStatChipHtml(roleLabel(rid), b.o, b.t, 'is-role-' + rid);
        });
      } else {
        var bySkill = st.bySkill || {};
        [
          { id: 'hp', key: 'skill_hp' },
          { id: 'en', key: 'skill_en' },
          { id: 'hybrid', key: 'skill_hybrid' }
        ].forEach(function (sk) {
          var b = bySkill[sk.id] || { t: 0, o: 0, m: 0 };
          if (!b.t) return;
          html += stickyStatChipHtml(t(sk.key), b.o, b.t, 'is-skill-' + sk.id);
        });
      }
      statsEl.innerHTML = html;
    } else if (statsEl) {
      statsEl.innerHTML = '';
    }
    if (st) paintStickyRoleDonut(st);
  }

  function setPctStickyVisible(on) {
    var bar = document.getElementById('colPctSticky');
    if (!bar) return;
    var want = !!on;
    bar.classList.toggle('is-on', want);
    bar.setAttribute('aria-hidden', want ? 'false' : 'true');
  }

  /** Sit the sticky % bar flush under .app-header (tuck 2px to seal the seam). */
  function syncPctStickyTop() {
    var bar = document.getElementById('colPctSticky');
    var header = document.querySelector('body.collections-page > .app-header');
    if (!bar) return;
    var h = 0;
    if (header) {
      try {
        /* Use bottom edge, not height — ceil(height) was 83 while header-inner ended at 82. */
        var bottom = header.getBoundingClientRect().bottom;
        h = Math.max(0, Math.round(bottom) - 2);
      } catch (_) {
        h = 0;
      }
    }
    bar.style.setProperty('--col-pct-sticky-top', h + 'px');
    return h;
  }

  /** True when the in-page gauge is fully above the sticky header (eligible for sticky HUD). */
  function pctStickyGaugeOffscreen() {
    var gauge = document.getElementById('colGauge');
    if (!gauge) return false;
    var headerH = syncPctStickyTop();
    var r = gauge.getBoundingClientRect();
    return r.bottom <= headerH + 4;
  }

  var _stickyDonutPaintCss = 0;
  function maybeRepaintStickyDonutOnResize() {
    var next = stickyDonutCssSize();
    if (next === _stickyDonutPaintCss) return;
    _stickyDonutPaintCss = next;
    try {
      paintStickyRoleDonut(computeStats(statsRows()));
    } catch (_) {}
  }

  /**
   * Sticky possession strip: only after gauge is off-screen AND user scrolls up.
   * Scroll-down (or gauge back in view / near top) hides it — no always-on while deep in page.
   */
  function initPctStickyObserver() {
    var gauge = document.getElementById('colGauge');
    var bar = document.getElementById('colPctSticky');
    if (!gauge || !bar) return;
    syncPctStickyTop();
    setPctStickyVisible(false);

    var lastY = pageScrollYCol();
    var upAccum = 0;
    var shown = false;
    var UP_NEED = 48; /* gentle upward pull */
    var DOWN_HIDE = 18; /* small down movement dismisses */
    var TOP_FORCE_HIDE = 40;

    function applyShown(want) {
      want = !!want;
      if (want === shown) return;
      shown = want;
      setPctStickyVisible(shown);
    }

    function updatePctStickyVisibility() {
      var y = pageScrollYCol();
      var d = y - lastY;
      lastY = y;

      if (y <= TOP_FORCE_HIDE || !pctStickyGaugeOffscreen()) {
        upAccum = 0;
        applyShown(false);
        return;
      }

      if (d < 0) {
        upAccum += -d;
        if (upAccum >= UP_NEED) applyShown(true);
      } else if (d > DOWN_HIDE) {
        upAccum = 0;
        applyShown(false);
      }
    }

    function onResizeSticky() {
      syncPctStickyTop();
      if (!pctStickyGaugeOffscreen()) {
        upAccum = 0;
        applyShown(false);
      }
      maybeRepaintStickyDonutOnResize();
    }

    window.addEventListener('scroll', updatePctStickyVisibility, { passive: true });
    window.addEventListener('resize', onResizeSticky, { passive: true });
    try {
      if (window.visualViewport) {
        window.visualViewport.addEventListener('resize', onResizeSticky, {
          passive: true
        });
      }
    } catch (_) {}
    if (typeof IntersectionObserver === 'function') {
      var io = new IntersectionObserver(
        function () {
          if (!pctStickyGaugeOffscreen()) {
            upAccum = 0;
            applyShown(false);
          }
        },
        { root: null, threshold: [0, 0.01, 0.1, 1] }
      );
      io.observe(gauge);
    }
  }

  function pageScrollYCol() {
    return Math.max(
      window.scrollY || 0,
      document.documentElement ? document.documentElement.scrollTop || 0 : 0,
      document.body ? document.body.scrollTop || 0 : 0
    );
  }

  function initCollectionsScrollTopFab() {
    var fab = document.getElementById('colScrollTopFab');
    if (!fab || fab.dataset.bound) return;
    fab.dataset.bound = '1';
    var lastSt = pageScrollYCol();
    var shown = false;
    var downAccum = 0;
    function update() {
      var st = pageScrollYCol();
      var topTol = 56;
      var jitUp = 14;
      var downNeed = 36;
      var d = st - lastSt;
      lastSt = st;
      if (st <= topTol) {
        shown = false;
        downAccum = 0;
      } else {
        if (d > 0) downAccum += d;
        if (d < -jitUp) {
          shown = false;
          downAccum = 0;
        } else if (downAccum >= downNeed) shown = true;
      }
      fab.hidden = !shown;
    }
    fab.addEventListener('click', function () {
      try {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      } catch (_) {
        window.scrollTo(0, 0);
      }
    });
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    update();
  }

  function toggleIncludeUlt() {
    if (state.type !== 'units') return;
    state.includeUlt = !state.includeUlt;
    persistIncludeUlt();
    refresh();
  }

  /** Locale WebP for Special Design mark — IMAGE_CDN when enabled (same as other UI art). */
  function specialDesignIconSrc() {
    var L = String(state.lang || 'EN').toUpperCase();
    if (L === 'JP') L = 'JA';
    if (L === 'KR') L = 'HR';
    if (L !== 'EN' && L !== 'JA' && L !== 'TW' && L !== 'HK' && L !== 'HR') L = 'EN';
    return imgUrl('/static/images/UI/collections_15_special_design_' + L + '.webp');
  }

  function syncSpecialDesignIcon() {
    var label = t('special_design');
    var L = String(state.lang || 'EN').toUpperCase();
    if (L === 'JP') L = 'JA';
    var shortLabel = L === 'TW' || L === 'HK' ? '特別' : '1.5';
    var img = document.getElementById('ggen15OnImg');
    var onBtn = document.getElementById('ggen15On');
    var fallback = document.getElementById('ggen15OnText');
    var src = specialDesignIconSrc();
    if (img) {
      img.src = src;
      img.alt = '';
    }
    if (fallback) fallback.textContent = shortLabel;
    if (onBtn) onBtn.setAttribute('aria-label', label);
    var offBtn = document.getElementById('ggen15Off');
    if (offBtn) offBtn.textContent = t('classic');
  }

  function syncLangUi() {
    var label = document.getElementById('colLangLabel');
    if (label) label.textContent = state.lang;
    document.querySelectorAll('#colLangDropdown .lang-option').forEach(function (opt) {
      var on = opt.getAttribute('data-lang') === state.lang;
      opt.classList.toggle('selected', on);
      opt.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }

  function closeLangDropdown() {
    var dd = document.getElementById('colLangDropdown');
    var btn = document.getElementById('colLangBtn');
    if (dd) {
      dd.classList.remove('active');
      dd.hidden = true;
    }
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  function toggleLangDropdown() {
    var dd = document.getElementById('colLangDropdown');
    var btn = document.getElementById('colLangBtn');
    if (!dd) return;
    var open = !dd.classList.contains('active');
    if (open) {
      dd.hidden = false;
      dd.classList.add('active');
      if (btn) btn.setAttribute('aria-expanded', 'true');
    } else {
      closeLangDropdown();
    }
  }

  function openAlipayhkModal() {
    var ov = document.getElementById('alipayhkOverlay');
    if (!ov) return;
    closeLangDropdown();
    ov.classList.add('active');
    ov.setAttribute('aria-hidden', 'false');
  }

  function closeAlipayhkModal() {
    var ov = document.getElementById('alipayhkOverlay');
    if (!ov || !ov.classList.contains('active')) return;
    ov.classList.remove('active');
    ov.setAttribute('aria-hidden', 'true');
  }

  window.openAlipayhkModal = openAlipayhkModal;
  window.closeAlipayhkModal = closeAlipayhkModal;

  function setLang(next) {
    var lc = normLang(next);
    if (lc === state.lang) {
      closeLangDropdown();
      return;
    }
    state.lang = lc;
    try {
      localStorage.setItem('ggen_collections_lang', state.lang);
      localStorage.setItem(LANG_STORAGE_KEY, state.lang === 'JA' ? 'JP' : state.lang);
    } catch (e) {}
    closeLangDropdown();
    applyUiLang();
    try {
      loadImage(imgUrl(shareJourneyArtPath()));
    } catch (_) {}
    loadCatalog();
  }

  var SHARE_SCENE_BGS = [
    '/static/images/Background/obg_012_garage.webp',
    '/static/images/Background/obg_021_office.webp'
  ];

  function pickShareSceneBg() {
    return SHARE_SCENE_BGS[(Math.random() * SHARE_SCENE_BGS.length) | 0];
  }

  function drawShareHeaderSceneArt(ctx, img, W, artH) {
    if (!img || !img.width || !img.height || artH <= 0) return;
    var destW = W;
    var destH = artH;
    var destX = 0;
    var destY = 0;
    var ir = img.width / img.height;
    var dr = destW / destH;
    var sx, sy, sw, sh;
    if (ir > dr) {
      sh = img.height;
      sw = sh * dr;
      sx = (img.width - sw) * 0.5;
      sy = 0;
    } else {
      sw = img.width;
      sh = sw / dr;
      sx = 0;
      sy = Math.max(0, (img.height - sh) * 0.25);
    }
    ctx.save();
    ctx.beginPath();
    ctx.rect(destX, destY, destW, destH);
    ctx.clip();
    ctx.globalAlpha = 0.5;
    ctx.drawImage(img, sx, sy, sw, sh, destX, destY, destW, destH);
    ctx.globalAlpha = 1;
    /* Even navy wash so text/gauge stay readable */
    ctx.fillStyle = 'rgba(10,14,23,0.48)';
    ctx.fillRect(destX, destY, destW, destH);
    var bottom = ctx.createLinearGradient(destX, destY + destH * 0.4, destX, destY + destH);
    bottom.addColorStop(0, 'rgba(10,14,23,0)');
    bottom.addColorStop(0.55, 'rgba(10,14,23,0.35)');
    bottom.addColorStop(1, 'rgba(10,14,23,0.95)');
    ctx.fillStyle = bottom;
    ctx.fillRect(destX, destY, destW, destH);
    ctx.restore();
  }

  var TYPE_ICON_UNIT_FILL = '/static/images/UI/UI_Gallery_Motif_MS.webp';
  var TYPE_ICON_SUPP_FILL = '/static/images/UI/wsc_g0010w00100.webp';
  var STAT_ICON_OWNED = '/static/images/UI/Ui_Secret_Clear_Icon.webp';
  var STAT_ICON_LB_MAX = '/static/images/UI/UI_Common_Icon_Grade_M_Max.webp';
  var SKILL_ICON_HP = '/static/images/Trait/trait_10010401.webp';
  var SKILL_ICON_EN = '/static/images/Trait/trait_10020501.webp';
  var SKILL_ICON_HYBRID = '/static/images/Trait/trait_10780401.webp';
  var ROLE_ICON = {
    '1': '/static/images/UI/UI_Common_TypeIcon_Attack_M.webp',
    '3': '/static/images/UI/UI_Common_TypeIcon_Support_M.webp',
    '2': '/static/images/UI/UI_Common_TypeIcon_Defense_M.webp'
  };
  /* Attack crimson / Support lemon / Durability blue — keep warm pair separable under glow */
  var DONUT_ROLE_COLORS = {
    '1': '#dc2626',
    '3': '#fde047',
    '2': '#3b82f6'
  };
  var DONUT_SKILL_COLORS = {
    hp: '#34d399',
    en: '#facc15',
    hybrid: '#a855f7'
  };
  var _liveDonutHits = [];
  var _donutHoverBound = false;
  var _donutAnimRaf = 0;
  var _donutAnimTypeKey = '';
  var _donutAnimating = false;

  function cancelDonutSegmentAnim() {
    if (_donutAnimRaf) {
      cancelAnimationFrame(_donutAnimRaf);
      _donutAnimRaf = 0;
    }
    _donutAnimating = false;
  }

  /** Ease-in-out so the fill stays readable (not a snap at the start). */
  function donutEaseOut(t) {
    var x = Math.max(0, Math.min(1, t));
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  }

  function donutBucketsFromStats(st) {
    st = st || {};
    if (state.type === 'supporters') {
      var bySkill = st.bySkill || {};
      return [
        {
          id: 'hp',
          label: t('skill_hp'),
          value: (bySkill.hp && bySkill.hp.o) || 0,
          maxed: (bySkill.hp && bySkill.hp.m) || 0,
          total: (bySkill.hp && bySkill.hp.t) || 0,
          color: DONUT_SKILL_COLORS.hp
        },
        {
          id: 'en',
          label: t('skill_en'),
          value: (bySkill.en && bySkill.en.o) || 0,
          maxed: (bySkill.en && bySkill.en.m) || 0,
          total: (bySkill.en && bySkill.en.t) || 0,
          color: DONUT_SKILL_COLORS.en
        },
        {
          id: 'hybrid',
          label: t('skill_hybrid'),
          value: (bySkill.hybrid && bySkill.hybrid.o) || 0,
          maxed: (bySkill.hybrid && bySkill.hybrid.m) || 0,
          total: (bySkill.hybrid && bySkill.hybrid.t) || 0,
          color: DONUT_SKILL_COLORS.hybrid
        }
      ];
    }
    var byRole = st.byRole || {};
    return ['1', '3', '2'].map(function (rid) {
      var b = byRole[rid] || { o: 0, m: 0, t: 0 };
      return {
        id: rid,
        label: roleLabel(rid),
        value: b.o || 0,
        maxed: b.m || 0,
        total: b.t || 0,
        color: DONUT_ROLE_COLORS[rid] || '#00d4ff'
      };
    });
  }

  function donutHexToRgb(hex) {
    var h = String(hex || '').replace('#', '');
    if (h.length === 3) {
      h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    }
    if (h.length !== 6) return { r: 0, g: 212, b: 255 };
    return {
      r: parseInt(h.slice(0, 2), 16),
      g: parseInt(h.slice(2, 4), 16),
      b: parseInt(h.slice(4, 6), 16)
    };
  }

  function donutHexToRgba(hex, alpha) {
    var c = donutHexToRgb(hex);
    return 'rgba(' + c.r + ',' + c.g + ',' + c.b + ',' + alpha + ')';
  }

  function donutMaxLbPct(b) {
    var owned = Number(b && b.value) || 0;
    var maxed = Number(b && b.maxed) || 0;
    if (owned <= 0) return 0;
    return Math.round((1000 * maxed) / owned) / 10;
  }

  function donutBucketTipText(b) {
    var tot = Number(b.total) || 0;
    var owned = Number(b.value) || 0;
    var maxed = Number(b.maxed) || 0;
    var pct = donutMaxLbPct(b);
    return (
      String(b.label || '') +
      ' ' +
      owned +
      (tot ? ' / ' + tot : '') +
      ' · ' +
      t('max_lb') +
      ' ' +
      maxed +
      (owned ? ' (' + pct + '%)' : '')
    );
  }

  function donutBucketTipHtml(b) {
    var tot = Number(b.total) || 0;
    var owned = Number(b.value) || 0;
    var maxed = Number(b.maxed) || 0;
    var pct = donutMaxLbPct(b);
    var meta =
      owned +
      (tot ? ' / ' + tot : '') +
      ' · ' +
      t('max_lb') +
      ' ' +
      maxed +
      (owned ? ' · ' + pct + '%' : '');
    return (
      '<div class="collections-donut-tip-name">' +
      esc(String(b.label || '')) +
      '</div>' +
      '<div class="collections-donut-tip-meta">' +
      esc(meta) +
      '</div>'
    );
  }

  /**
   * Amicro-style rounded donut.
   * Slice angle = catalog share. Owned = solid bright bar.
   * opts.segProgress: optional 0–1 per visible segment (donut-segments reveal).
   */
  function drawRoundedRoleDonut(ctx, cx, cy, size, buckets, opts) {
    opts = opts || {};
    var outer = size / 2;
    var trackR = outer * 0.82;
    var stroke = opts.stroke != null ? opts.stroke : Math.max(7, size * 0.085);
    var gapRad = opts.gap != null ? opts.gap : 0.14;
    var complete = !!opts.complete;
    var perfect = !!opts.perfect;
    var iconImg = opts.iconImg || null;
    var segProgress = opts.segProgress;
    var hits = [];

    ctx.save();
    /* Keep hole clean behind the type motif — no gold wash */
    ctx.beginPath();
    ctx.arc(cx, cy, trackR * 0.62, 0, Math.PI * 2);
    var soft = ctx.createRadialGradient(cx, cy, 4, cx, cy, trackR);
    soft.addColorStop(0, 'rgba(0,212,255,0.05)');
    soft.addColorStop(0.55, 'rgba(0,212,255,0.015)');
    soft.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = soft;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(cx, cy, trackR, 0, Math.PI * 2);
    ctx.strokeStyle = perfect
      ? 'rgba(255,215,0,0.2)'
      : complete
        ? 'rgba(122,240,255,0.18)'
        : 'rgba(255,255,255,0.1)';
    ctx.lineWidth = stroke;
    ctx.stroke();

    if (complete || perfect) {
      ctx.beginPath();
      ctx.arc(cx, cy, trackR + stroke * 0.55, 0, Math.PI * 2);
      ctx.strokeStyle = perfect ? 'rgba(255,228,140,0.32)' : 'rgba(122,240,255,0.26)';
      ctx.lineWidth = perfect ? 1.35 : 1.1;
      ctx.stroke();
    }

    var list = (buckets || []).filter(function (b) {
      return b && (Number(b.total) > 0 || Number(b.value) > 0);
    });
    var catalogSum = 0;
    for (var i = 0; i < list.length; i++) {
      catalogSum += Math.max(Number(list[i].total) || 0, Number(list[i].value) || 0);
    }

    if (catalogSum > 0) {
      var start = -Math.PI / 2;
      for (var j = 0; j < list.length; j++) {
        var b = list[j];
        var tot = Math.max(Number(b.total) || 0, Number(b.value) || 0);
        var owned = Math.min(tot, Number(b.value) || 0);
        var sweep = (tot / catalogSum) * Math.PI * 2;
        var g = list.length === 1 ? gapRad * 0.55 : gapRad;
        var a0 = start + g * 0.5;
        var a1 = start + sweep - g * 0.5;
        var span = a1 - a0;
        var p = 1;
        if (segProgress && segProgress.length) {
          p = Number(segProgress[j]);
          if (!Number.isFinite(p)) p = 1;
          p = Math.max(0, Math.min(1, p));
        }
        if (span > 0.02) {
          var baseColor = b.color || '#00d4ff';
          if (p > 0.001) {
            var aVis = a0 + span * p;
            /* Catalog slot — quiet track (grows with segment reveal) */
            ctx.beginPath();
            ctx.arc(cx, cy, trackR, a0, aVis);
            ctx.strokeStyle = donutHexToRgba(baseColor, 0.14);
            ctx.lineWidth = stroke;
            ctx.lineCap = 'round';
            ctx.shadowBlur = 0;
            ctx.stroke();

            if (owned > 0 && tot > 0) {
              var ownFrac = owned / tot;
              var aOwn = a0 + span * ownFrac * p;
              if (aOwn > a0 + 0.015) {
                /* Possession — bright clear solid bar */
                ctx.beginPath();
                ctx.arc(cx, cy, trackR, a0, aOwn);
                ctx.strokeStyle = donutHexToRgba(baseColor, 0.92);
                ctx.lineWidth = stroke;
                ctx.lineCap = 'round';
                ctx.shadowBlur = 0;
                ctx.stroke();
              }
            }
          }

          /* Final angles for hit-testing (even mid-anim) */
          hits.push({
            a0: a0,
            a1: a1,
            r: trackR,
            stroke: stroke + 2,
            tip: donutBucketTipText(b),
            tipHtml: donutBucketTipHtml(b),
            color: baseColor,
            bucket: b
          });
        }
        start += sweep;
      }
    }

    if (perfect) {
      ctx.beginPath();
      ctx.arc(cx, cy, trackR + stroke * 0.55, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(255,228,140,0.28)';
      ctx.lineWidth = 1.2;
      ctx.shadowBlur = 0;
      ctx.stroke();
    }

    if (iconImg) {
      var innerClear = (trackR - stroke * 0.55) * 2;
      var iconBox = innerClear * 0.92;
      var iw = iconImg.naturalWidth || iconImg.width || iconBox;
      var ih = iconImg.naturalHeight || iconImg.height || iconBox;
      if (!iw || !ih) {
        iw = iconBox;
        ih = iconBox;
      }
      var fit = Math.min(iconBox / iw, iconBox / ih);
      var dw = iw * fit;
      var dh = ih * fit;
      ctx.shadowColor = 'rgba(0,0,0,0.55)';
      ctx.shadowBlur = 14;
      ctx.shadowOffsetY = 4;
      ctx.drawImage(iconImg, cx - dw / 2, cy - dh / 2, dw, dh);
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;
    }
    ctx.restore();
    return hits;
  }

  function donutAriaSummary(buckets) {
    return (buckets || []).map(donutBucketTipText).join('; ');
  }

  function ensureDonutTipEl() {
    var tip = document.getElementById('colDonutTip');
    if (tip) return tip;
    tip = document.createElement('div');
    tip.id = 'colDonutTip';
    tip.className = 'collections-donut-tip';
    tip.hidden = true;
    tip.setAttribute('role', 'tooltip');
    var host = document.getElementById('colGauge') || document.body;
    host.appendChild(tip);
    return tip;
  }

  function hideDonutTip() {
    var tip = document.getElementById('colDonutTip');
    if (tip) {
      tip.hidden = true;
      tip.classList.remove('is-open');
      tip.innerHTML = '';
    }
    var canvas = document.getElementById('colRoleDonut');
    if (canvas) canvas.style.cursor = '';
  }

  function showDonutTip(hit, clientX, clientY) {
    if (_donutAnimating) return;
    if (!hit) {
      hideDonutTip();
      return;
    }
    var tip = ensureDonutTipEl();
    var gauge = document.getElementById('colGauge');
    var canvas = document.getElementById('colRoleDonut');
    if (canvas) canvas.style.cursor = 'pointer';
    tip.hidden = false;
    tip.classList.add('is-open');
    tip.innerHTML = hit.tipHtml || esc(hit.tip || '');
    if (gauge && clientX != null) {
      var gRect = gauge.getBoundingClientRect();
      var tipW = tip.offsetWidth || 148;
      var tipH = tip.offsetHeight || 72;
      var left = clientX - gRect.left - tipW / 2;
      var top = clientY - gRect.top - tipH - 12;
      if (left < 8) left = 8;
      if (left + tipW > gRect.width - 8) left = Math.max(8, gRect.width - tipW - 8);
      if (top < 8) top = clientY - gRect.top + 16;
      tip.style.left = Math.round(left) + 'px';
      tip.style.top = Math.round(top) + 'px';
    }
  }

  function hitTestDonutSlice(x, y, cssSize) {
    var cx = cssSize / 2;
    var cy = cssSize / 2;
    var dx = x - cx;
    var dy = y - cy;
    var dist = Math.sqrt(dx * dx + dy * dy);
    var ang = Math.atan2(dy, dx);
    var hits = _liveDonutHits || [];
    for (var i = 0; i < hits.length; i++) {
      var h = hits[i];
      var half = (h.stroke || 9) * 0.7;
      if (dist < h.r - half || dist > h.r + half) continue;
      var a0 = h.a0;
      var a1 = h.a1;
      var a = ang;
      while (a < a0) a += Math.PI * 2;
      while (a > a0 + Math.PI * 2) a -= Math.PI * 2;
      if (a >= a0 && a <= a1) return h;
    }
    return null;
  }

  function bindDonutHover(canvas, cssSize) {
    if (!canvas || _donutHoverBound) return;
    _donutHoverBound = true;
    var pinned = null;
    canvas.addEventListener('mousemove', function (ev) {
      if (ev.pointerType === 'touch') return;
      var rect = canvas.getBoundingClientRect();
      var x = ((ev.clientX - rect.left) / rect.width) * cssSize;
      var y = ((ev.clientY - rect.top) / rect.height) * cssSize;
      var hit = hitTestDonutSlice(x, y, cssSize);
      pinned = null;
      if (!hit) {
        hideDonutTip();
        return;
      }
      showDonutTip(hit, ev.clientX, ev.clientY);
    });
    canvas.addEventListener('mouseleave', function () {
      if (!pinned) hideDonutTip();
    });
    canvas.addEventListener('click', function (ev) {
      var rect = canvas.getBoundingClientRect();
      var x = ((ev.clientX - rect.left) / rect.width) * cssSize;
      var y = ((ev.clientY - rect.top) / rect.height) * cssSize;
      var hit = hitTestDonutSlice(x, y, cssSize);
      if (!hit) {
        pinned = null;
        hideDonutTip();
        return;
      }
      pinned = hit;
      showDonutTip(hit, ev.clientX, ev.clientY);
    });
  }

  /** Full labels for share PNG — role/skill + Max LB % only (matches live tip tone). */
  function drawShareDonutLegend(ctx, x, y, buckets) {
    var lbShort = t('max_lb');
    var rowH = Math.max(18, shareTextLineH(13) + 2);
    var list = buckets || [];
    var maxLineW = Math.max(80, SHARE_REPORT_TARGET_W - x - 44);
    ctx.save();
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    for (var i = 0; i < list.length; i++) {
      var b = list[i];
      var cy = y + i * rowH + rowH / 2;
      var pct = donutMaxLbPct(b);
      ctx.beginPath();
      ctx.arc(x + 5, cy, 4, 0, Math.PI * 2);
      ctx.fillStyle = b.color || '#00d4ff';
      ctx.fill();
      ctx.fillStyle = '#f0f2f7';
      ctx.font = uiCanvasFont(13, '600');
      var line = String(b.label || '') + ' - ' + lbShort + ' (' + pct + '%)';
      ctx.fillText(shareFitText(ctx, line, maxLineW), x + 14, cy);
    }
    ctx.restore();
    return list.length * rowH;
  }

  /** Sticky bar donut CSS px — match .collections-pct-sticky-donut-wrap (44 mobile / 64 desktop). */
  function stickyDonutCssSize() {
    var wrap = document.querySelector('.collections-pct-sticky-donut-wrap');
    if (wrap) {
      var w = 0;
      try {
        w = Math.round(wrap.getBoundingClientRect().width || 0);
      } catch (_) {
        w = 0;
      }
      if (w >= 32) return w;
    }
    try {
      if (window.matchMedia && window.matchMedia('(min-width:721px)').matches) return 64;
    } catch (_) {}
    return 44;
  }

  /** Mini role / budget ring for the sticky possession bar. */
  function paintStickyRoleDonut(st) {
    try {
      var canvas = document.getElementById('colRoleDonutSticky');
      if (!canvas || !st) return;
      var buckets = donutBucketsFromStats(st);
      var complete = st.total > 0 && st.owned >= st.total;
      var perfect = complete && st.maxed >= (st.lbEligible || 0);
      var dpr = window.devicePixelRatio || 1;
      var css = stickyDonutCssSize();
      _stickyDonutPaintCss = css;
      canvas.width = css * dpr;
      canvas.height = css * dpr;
      /* Size via wrap CSS — do not force inline 64px (overlaps % on mobile). */
      canvas.style.width = '';
      canvas.style.height = '';
      var ctx = canvas.getContext('2d');
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, css, css);
      var icNow = document.getElementById('colGaugeTypeIc');
      var stroke = css >= 56 ? 5 : 4;
      drawRoundedRoleDonut(ctx, css / 2, css / 2, css, buckets, {
        complete: complete,
        perfect: perfect,
        iconImg: icNow && icNow.complete ? icNow : null,
        stroke: stroke,
        gap: 0.16
      });
      canvas.setAttribute('aria-label', donutAriaSummary(buckets));
    } catch (_) {}
  }

  function paintLiveRoleDonut(st) {
    var canvas = document.getElementById('colRoleDonut');
    if (!canvas) return;
    cancelDonutSegmentAnim();
    hideDonutTip();
    var buckets = donutBucketsFromStats(st);
    var complete = st.total > 0 && st.owned >= st.total;
    var perfect = complete && st.maxed >= (st.lbEligible || 0);
    var dpr = window.devicePixelRatio || 1;
    var css = 132;
    canvas.width = css * dpr;
    canvas.height = css * dpr;
    canvas.style.width = css + 'px';
    canvas.style.height = css + 'px';
    var ctx = canvas.getContext('2d');
    var ic = document.getElementById('colGaugeTypeIc');
    /* Supporter/unit motif swap loads a new src — must not re-enter paint and kill the reveal. */
    if (ic) {
      ic.onload = function () {
        if (_donutAnimating) return;
        var next = computeStats(statsRows());
        paintLiveRoleDonut(next);
        paintStickyRoleDonut(next);
      };
    }
    var segCount = buckets.filter(function (b) {
      return b && (Number(b.total) > 0 || Number(b.value) > 0);
    }).length;
    var typeKey = String(state.type || 'units');
    var shouldAnim =
      segCount > 0 && typeKey !== _donutAnimTypeKey && !prefersReducedMotion();
    _donutAnimTypeKey = typeKey;

    function paintFrame(segProgress) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, css, css);
      var icNow = document.getElementById('colGaugeTypeIc');
      var opts = {
        complete: complete,
        perfect: perfect,
        iconImg: icNow && icNow.complete ? icNow : null,
        stroke: 9,
        gap: 0.16
      };
      if (segProgress) opts.segProgress = segProgress;
      _liveDonutHits = drawRoundedRoleDonut(ctx, css / 2, css / 2, css, buckets, opts);
    }

    canvas.setAttribute('aria-label', donutAriaSummary(buckets));
    bindDonutHover(canvas, css);
    var leg = document.getElementById('colDonutLegend');
    if (leg) {
      leg.innerHTML = '';
      leg.hidden = true;
    }

    if (!shouldAnim) {
      paintFrame(null);
      paintStickyRoleDonut(st);
      return;
    }

    /* Donut-segments: staggered arc grow-in — slow enough to read (collections HUD only). */
    var DUR = 900;
    var STAGGER = 120;
    var segDur = Math.max(420, DUR - STAGGER * Math.max(0, segCount - 1));
    var zeros = [];
    var z;
    for (z = 0; z < segCount; z++) zeros.push(0);
    _donutAnimating = true;
    paintFrame(zeros);
    paintStickyRoleDonut(st);
    var t0 = performance.now();
    function tick(now) {
      var elapsed = now - t0;
      var progs = [];
      var i;
      for (i = 0; i < segCount; i++) {
        progs.push(donutEaseOut((elapsed - i * STAGGER) / segDur));
      }
      paintFrame(progs);
      if (elapsed < DUR) {
        _donutAnimRaf = requestAnimationFrame(tick);
      } else {
        _donutAnimRaf = 0;
        _donutAnimating = false;
        paintFrame(null);
        paintStickyRoleDonut(st);
      }
    }
    _donutAnimRaf = requestAnimationFrame(tick);
  }

  var wasComplete = false;
  var wasPerfect = false;
  var lastPctKey = '';
  var successCheckTimer = null;
  var reelBlurRaf = 0;

  function prefersReducedMotion() {
    try {
      return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    } catch (e) {
      return false;
    }
  }

  function flashSuccessCheck() {
    var el = document.getElementById('colSuccessCheck');
    if (!el) return;
    if (prefersReducedMotion()) {
      el.setAttribute('data-state', 'in');
      clearTimeout(successCheckTimer);
      successCheckTimer = setTimeout(function () {
        el.setAttribute('data-state', 'out');
      }, 1400);
      return;
    }
    el.setAttribute('data-state', 'out');
    var path = el.querySelector('path');
    if (path) {
      path.style.animation = 'none';
      void path.offsetWidth;
      path.style.animation = '';
    }
    void el.offsetWidth;
    el.setAttribute('data-state', 'in');
    clearTimeout(successCheckTimer);
    successCheckTimer = setTimeout(function () {
      el.setAttribute('data-state', 'out');
    }, 2000);
  }

  function pctDisplayKey(pct) {
    var whole = Math.floor(pct);
    var frac = Math.round((pct - whole) * 10);
    return String(whole) + (frac ? '.' + frac : '');
  }

  function buildPctReelHtml(text, animate) {
    var reduce = prefersReducedMotion();
    var doSpin = !!animate && !reduce;
    var html = '<span class="t-reel" aria-label="' + esc(text) + '%">';
    var col = 0;
    for (var i = 0; i < text.length; i++) {
      var ch = text.charAt(i);
      if (ch === '.') {
        html += '<span class="t-reel-punct">.</span>';
        continue;
      }
      var digit = parseInt(ch, 10);
      if (!Number.isFinite(digit)) continue;
      var spins = doSpin ? 2 + (col % 2) : 0;
      var fid = 'colReelBlur' + col;
      var cells = '';
      var copies = spins + 1;
      var c;
      var d;
      for (c = 0; c < copies; c++) {
        for (d = 0; d < 10; d++) {
          cells += '<span class="t-reel-digit">' + d + '</span>';
        }
      }
      html +=
        '<span class="t-reel-col">' +
        '<svg class="t-reel-svg-defs" aria-hidden="true" focusable="false">' +
        '<defs><filter id="' +
        fid +
        '" x="-20%" y="-20%" width="140%" height="140%">' +
        '<feGaussianBlur class="t-reel-fe" in="SourceGraphic" stdDeviation="0 0"/>' +
        '</filter></defs></svg>' +
        '<span class="t-reel-strip" data-spins="' +
        spins +
        '" data-digit="' +
        digit +
        '" style="filter:url(#' +
        fid +
        ')">' +
        cells +
        '</span></span>';
      col++;
    }
    html += '<span class="t-digit t-digit--pct">%</span></span>';
    return html;
  }

  function runPctReelSpin(pctEl) {
    if (!pctEl || prefersReducedMotion()) {
      if (pctEl) {
        var strips0 = pctEl.querySelectorAll('.t-reel-strip');
        for (var s0 = 0; s0 < strips0.length; s0++) {
          var dig0 = parseInt(strips0[s0].getAttribute('data-digit') || '0', 10);
          strips0[s0].style.transition = 'none';
          strips0[s0].style.transform = 'translateY(-' + dig0 + 'em)';
        }
      }
      return;
    }
    if (reelBlurRaf) {
      cancelAnimationFrame(reelBlurRaf);
      reelBlurRaf = 0;
    }
    var cols = pctEl.querySelectorAll('.t-reel-col');
    var cs = getComputedStyle(pctEl);
    var durMs = parseFloat(cs.getPropertyValue('--reel-dur')) || 980;
    if (durMs < 50) durMs = 980;
    var staggerMs = parseFloat(cs.getPropertyValue('--reel-stagger')) || 75;
    var blurMax = parseFloat(cs.getPropertyValue('--reel-spin-blur')) || 2.5;
    var ease = (cs.getPropertyValue('--reel-ease') || 'cubic-bezier(0.16, 1, 0.3, 1)').trim();
    var jobs = [];
    for (var i = 0; i < cols.length; i++) {
      var strip = cols[i].querySelector('.t-reel-strip');
      var fe = cols[i].querySelector('.t-reel-fe');
      if (!strip) continue;
      var spins = parseInt(strip.getAttribute('data-spins') || '0', 10) || 0;
      var digit = parseInt(strip.getAttribute('data-digit') || '0', 10) || 0;
      var delay = i * staggerMs;
      var target = spins * 10 + digit;
      strip.style.transition = 'none';
      strip.style.transform = 'translateY(0)';
      if (fe) fe.setAttribute('stdDeviation', '0 ' + blurMax);
      jobs.push({ strip: strip, fe: fe, target: target, delay: delay });
    }
    void pctEl.offsetWidth;
    var t0 = performance.now();
    for (var j = 0; j < jobs.length; j++) {
      var job = jobs[j];
      job.strip.style.transition =
        'transform ' + durMs + 'ms ' + ease + ' ' + job.delay + 'ms';
      job.strip.style.transform = 'translateY(-' + job.target + 'em)';
    }
    function tick(now) {
      var any = false;
      for (var k = 0; k < jobs.length; k++) {
        var jb = jobs[k];
        if (!jb.fe) continue;
        var start = t0 + jb.delay;
        var end = start + durMs;
        if (now < start) {
          jb.fe.setAttribute('stdDeviation', '0 ' + blurMax);
          any = true;
          continue;
        }
        if (now >= end) {
          jb.fe.setAttribute('stdDeviation', '0 0');
          continue;
        }
        var t = (now - start) / durMs;
        var blur = blurMax * (1 - t) * (1 - t);
        jb.fe.setAttribute('stdDeviation', '0 ' + blur.toFixed(2));
        any = true;
      }
      if (any) reelBlurRaf = requestAnimationFrame(tick);
      else reelBlurRaf = 0;
    }
    reelBlurRaf = requestAnimationFrame(tick);
  }

  function setGaugeRing(pct) {
    var ring = document.getElementById('colPctRing');
    if (!ring) return;
    var p = Math.max(0, Math.min(100, Number(pct) || 0));
    var apply = function () {
      ring.style.strokeDashoffset = String(100 - p);
    };
    if (ring.style.strokeDashoffset === '' || ring.style.strokeDashoffset === '100') {
      ring.style.strokeDashoffset = '100';
      requestAnimationFrame(apply);
    } else {
      apply();
    }
  }

  function syncGaugeTypeIcon() {
    var ic = document.getElementById('colGaugeTypeIc');
    var gauge = document.getElementById('colGauge');
    var isSupp = state.type === 'supporters';
    if (gauge) gauge.setAttribute('data-type', isSupp ? 'supporters' : 'units');
    var fillUrl = imgUrl(isSupp ? TYPE_ICON_SUPP_FILL : TYPE_ICON_UNIT_FILL);
    if (ic && ic.getAttribute('src') !== fillUrl) ic.setAttribute('src', fillUrl);
  }

  function statLeadHtml(kind, roleId) {
    if (kind === 'owned') {
      return (
        '<img class="collections-stat-k-ic collections-stat-k-ic--lg" src="' +
        esc(imgUrl(STAT_ICON_OWNED)) +
        '" alt="" width="18" height="18" loading="lazy" decoding="async">'
      );
    }
    if (kind === 'max_lb') {
      var star =
        '<img src="' +
        esc(imgUrl(STAT_ICON_LB_MAX)) +
        '" alt="" width="14" height="14" loading="lazy" decoding="async">';
      return '<span class="collections-stat-stars" aria-hidden="true">' + star + star + star + '</span>';
    }
    if (kind === 'lb_progress') {
      var lbStar =
        '<img src="' +
        esc(imgUrl(LB_ICONS.Neutral)) +
        '" alt="" width="14" height="14" loading="lazy" decoding="async">';
      return '<span class="collections-stat-stars" aria-hidden="true">' + lbStar + lbStar + '</span>';
    }
    if (kind === 'limited') {
      return (
        '<span class="collections-stat-lim-banner" aria-hidden="true">' +
        limitedUrBadgeHtml(limitedWord(), 'chip') +
        '</span>'
      );
    }
    if (kind === 'role') {
      var path = ROLE_ICON[String(roleId)] || '';
      if (!path) return '';
      return (
        '<img class="collections-stat-k-ic" src="' +
        esc(imgUrl(path)) +
        '" alt="" width="16" height="16" loading="lazy" decoding="async">'
      );
    }
    if (kind === 'skill') {
      var skillPath =
        roleId === 'hp'
          ? SKILL_ICON_HP
          : roleId === 'en'
            ? SKILL_ICON_EN
            : roleId === 'hybrid'
              ? SKILL_ICON_HYBRID
              : '';
      if (!skillPath) return '';
      return (
        '<img class="collections-stat-k-ic" src="' +
        esc(imgUrl(skillPath)) +
        '" alt="" width="16" height="16" loading="lazy" decoding="async">'
      );
    }
    return '';
  }

  function waveLoaderHtml() {
    var bars = '';
    for (var i = 0; i < 12; i++) {
      bars += '<i class="collections-wave-bar" style="--i:' + i + '"></i>';
    }
    return (
      '<div class="collections-wave-loader" role="status" aria-live="polite">' +
      '<div class="collections-wave-track" aria-hidden="true">' +
      bars +
      '<span class="collections-wave-ball"></span>' +
      '</div>' +
      '<span class="collections-wave-caption">' +
      esc(t('loading')) +
      '</span>' +
      '</div>'
    );
  }

  function statBarPct(num, den) {
    if (!den || den <= 0) return 0;
    return Math.max(0, Math.min(100, (100 * num) / den));
  }

  function renderStats() {
    var rows = statsRows();
    var st = computeStats(rows);
    var pctEl = document.getElementById('colPct');
    var label = document.getElementById('colPctLabel');
    var badge = document.getElementById('colCompleteBadge');
    var hud = document.getElementById('colHud');
    var gauge = document.getElementById('colGauge');
    var complete = st.total > 0 && st.owned >= st.total;
    var perfect = complete && st.maxed >= (st.lbEligible || 0);

    syncGaugeTypeIcon();

    if (pctEl) {
      var key = pctDisplayKey(st.pct);
      var changed = key !== lastPctKey;
      if (changed || !pctEl.querySelector('.t-reel')) {
        pctEl.innerHTML = buildPctReelHtml(key, changed || lastPctKey === '');
        lastPctKey = key;
        requestAnimationFrame(function () {
          runPctReelSpin(pctEl);
        });
      }
    }
    if (label) label.textContent = t('possession') + ' · ' + typeTitle();
    syncUltChipUi();
    syncPctSticky(st);
    if (badge) {
      badge.hidden = !complete;
      badge.textContent = perfect ? t('complete_max') : t('complete');
      badge.classList.toggle('is-perfect', perfect);
    }
    if (hud) {
      hud.classList.toggle('is-complete', complete);
      hud.classList.toggle('is-perfect', perfect);
    }
    document.body.classList.toggle('collections-perfect', !!perfect);
    if (gauge) {
      gauge.classList.toggle('is-complete', complete);
      gauge.classList.toggle('is-perfect', perfect);
      if ((perfect && !wasPerfect) || (complete && !wasComplete && !perfect)) {
        gauge.classList.remove('is-complete-pop');
        void gauge.offsetWidth;
        gauge.classList.add('is-complete-pop');
      }
    }
    wasComplete = complete;
    wasPerfect = perfect;

    paintLiveRoleDonut(st);

    var strip = document.getElementById('colStatStrip');
    if (!strip) return;
    var cells = [
      {
        k: t('owned'),
        v: st.owned + '<em> / ' + st.total + '</em>',
        cls: 'collections-stat--accent',
        pct: statBarPct(st.owned, st.total),
        lead: 'owned'
      },
      {
        k: t('max_lb'),
        v: st.maxed + '<em> / ' + st.total + '</em>',
        cls: 'collections-stat--gold collections-stat--split',
        pct: statBarPct(st.maxed, st.total),
        lead: 'max_lb',
        splitRight: {
          k: t('lb_progress'),
          v: st.lbTotal + '<em> / ' + st.lbMax + '</em>',
          pct: statBarPct(st.lbTotal, st.lbMax),
          lead: 'lb_progress'
        }
      },
      {
        k: t('owned'),
        v: st.limOwned + '<em> / ' + st.limTotal + '</em>',
        cls: 'collections-stat--orange',
        pct: statBarPct(st.limOwned, st.limTotal),
        lead: 'limited'
      }
    ];
    if (state.type !== 'supporters') {
      ['1', '3', '2'].forEach(function (rid) {
        var b = st.byRole[rid];
        cells.push({
          k: t('role_owned', { role: roleLabel(rid) }),
          v: b.o + '<em> / ' + b.t + '</em><span class="collections-stat-sub"> · ' + esc(t('max_lb')) + ' ' + (b.m || 0) + '</span>',
          cls: 'collections-stat--role-' + rid,
          pct: statBarPct(b.o, b.t),
          lead: 'role',
          roleId: rid
        });
      });
    } else {
      [
        { id: 'hp', key: 'skill_hp' },
        { id: 'en', key: 'skill_en' },
        { id: 'hybrid', key: 'skill_hybrid' }
      ].forEach(function (sk) {
        var b = st.bySkill[sk.id] || { t: 0, o: 0, m: 0 };
        cells.push({
          k: t(sk.key),
          v: b.o + '<em> / ' + b.t + '</em><span class="collections-stat-sub"> · ' + esc(t('max_lb')) + ' ' + (b.m || 0) + '</span>',
          cls: 'collections-stat--skill-' + sk.id,
          pct: statBarPct(b.o, b.t),
          lead: 'skill',
          roleId: sk.id
        });
      });
    }
    strip.innerHTML = cells
      .map(function (c) {
        if (c.splitRight) {
          return (
            '<div class="collections-stat ' +
            c.cls +
            '"><div class="collections-stat-split">' +
            '<div class="collections-stat-half"><div class="collections-stat-k">' +
            statLeadHtml(c.lead, c.roleId) +
            '<span class="collections-stat-k-txt">' +
            esc(c.k) +
            '</span></div><div class="collections-stat-v">' +
            c.v +
            '</div><div class="collections-stat-bar" aria-hidden="true"><i style="width:0%" data-pct="' +
            (c.pct != null ? c.pct : 0) +
            '"></i></div></div>' +
            '<div class="collections-stat-half"><div class="collections-stat-k">' +
            statLeadHtml(c.splitRight.lead, c.splitRight.roleId) +
            '<span class="collections-stat-k-txt">' +
            esc(c.splitRight.k) +
            '</span></div><div class="collections-stat-v">' +
            c.splitRight.v +
            '</div><div class="collections-stat-bar" aria-hidden="true"><i style="width:0%" data-pct="' +
            (c.splitRight.pct != null ? c.splitRight.pct : 0) +
            '"></i></div></div>' +
            '</div></div>'
          );
        }
        return (
          '<div class="collections-stat ' +
          c.cls +
          '"><div class="collections-stat-k">' +
          statLeadHtml(c.lead, c.roleId) +
          '<span class="collections-stat-k-txt">' +
          esc(c.k) +
          '</span></div><div class="collections-stat-v">' +
          c.v +
          '</div><div class="collections-stat-bar" aria-hidden="true"><i style="width:0%" data-pct="' +
          (c.pct != null ? c.pct : 0) +
          '"></i></div></div>'
        );
      })
      .join('');
    requestAnimationFrame(function () {
      var fills = strip.querySelectorAll('.collections-stat-bar>i');
      for (var i = 0; i < fills.length; i++) {
        var el = fills[i];
        var pctAttr = el.getAttribute('data-pct');
        el.style.width = (pctAttr != null ? pctAttr : 0) + '%';
      }
    });
  }

  function typeTitle() {
    return state.type === 'supporters' ? t('supporters') : t('units');
  }

  function lbIconSlots(lb) {
    if (lb <= 0) return null;
    if (lb === 1) return ['Neutral', 'None', 'None'];
    if (lb === 2) return ['Neutral', 'Neutral', 'None'];
    return ['Max', 'Max', 'Max'];
  }

  function lbIconsHtml(lb) {
    var slots = lbIconSlots(lb);
    if (!slots) return '';
    return (
      '<span class="col-card-lb-icons" aria-hidden="true">' +
      slots
        .map(function (k) {
          return '<img src="' + esc(imgUrl(LB_ICONS[k])) + '" alt="" loading="lazy" decoding="async">';
        })
        .join('') +
      '</span>'
    );
  }

  function lbTitle(lb) {
    if (lb < 0) return t('unowned');
    return 'LB' + lb;
  }

  function limitedWord() {
    return t('limited');
  }

  function rarityKey(row) {
    var r = String((row && row.rarity) || 'UR').toUpperCase();
    if (RARITY_FRAME_MAP[r]) return r;
    return 'UR';
  }

  function thumbHtml(row, idx) {
    var r = rarityKey(row);
    var media = rowDisplayMedia(row);
    var thum = imgUrl(media.thum || '');
    var eager = typeof idx === 'number' && idx < EAGER_THUMB_COUNT;
    var loadAttr = eager
      ? 'loading="eager" decoding="async" fetchpriority="high"'
      : 'loading="lazy" decoding="async"';
    var chromeLoad = 'loading="lazy" decoding="async"';
    var portrait = thum
      ? '<img class="list-thumb-portrait" src="' +
        esc(thum) +
        '" alt="" ' +
        loadAttr +
        '>'
      : '<div class="list-thumb-placeholder" style="display:flex"></div>';

    if (state.type === 'supporters') {
      var fr = SUPPORTER_TB_FRAME_MAP[r] || SUPPORTER_TB_FRAME_MAP.UR;
      return (
        '<div class="tb-supp-tb-composite col-card-thumb-inner">' +
        '<div class="tb-supp-tb-back"><img class="list-thumb-base" src="' +
        esc(imgUrl(TB_SUPPORTER_TB_BASE)) +
        '" alt="" ' +
        chromeLoad +
        '></div>' +
        '<div class="list-thumb-portrait-wrap tb-supp-tb-portrait-wrap">' +
        portrait +
        '</div>' +
        '<img class="tb-supp-tb-side tb-supp-tb-side--left" src="' +
        esc(imgUrl(fr.lr)) +
        '" alt="" ' +
        chromeLoad +
        '>' +
        '<img class="tb-supp-tb-side tb-supp-tb-side--right" src="' +
        esc(imgUrl(fr.lr)) +
        '" alt="" ' +
        chromeLoad +
        '>' +
        '<img class="tb-supp-tb-end tb-supp-tb-top" src="' +
        esc(imgUrl(fr.tb)) +
        '" alt="" ' +
        chromeLoad +
        '>' +
        '<img class="tb-supp-tb-end tb-supp-tb-bottom" src="' +
        esc(imgUrl(fr.tb)) +
        '" alt="" ' +
        chromeLoad +
        '>' +
        '</div>'
      );
    }

    var basePath = RARITY_BASE_MAP[r] || RARITY_BASE_MAP.UR;
    var framePath = RARITY_FRAME_MAP[r] || RARITY_FRAME_MAP.UR;
    var baseU = imgUrl(basePath);
    var frameU = imgUrl(framePath);
    var maskCss = baseU.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
    return (
      '<div class="list-thumb-composite list-thumb-has-frame col-card-thumb-inner" style="--thumb-inner-mask:url(\'' +
      maskCss +
      '\')">' +
      '<div class="list-thumb-back"><img class="list-thumb-base" src="' +
      esc(baseU) +
      '" alt="" ' +
      chromeLoad +
      '></div>' +
      '<div class="list-thumb-portrait-wrap">' +
      portrait +
      '</div>' +
      (row.is_ultimate
        ? '<div class="list-thumb-icons"><span class="list-thumb-icon-wrap"><img class="list-thumb-acq-icon" src="' +
          esc(imgUrl(ULT_ICON)) +
          '" alt="ULT" ' +
          chromeLoad +
          '></span></div>'
        : '') +
      '<img class="list-thumb-frame" src="' +
      esc(frameU) +
      '" alt="" ' +
      chromeLoad +
      '>' +
      '</div>'
    );
  }

  function renderGrid() {
    var grid = document.getElementById('colGrid');
    var status = document.getElementById('colStatus');
    if (!grid) return;
    var rows = filteredList();
    if (status) {
      status.textContent = t('showing', {
        n: rows.length,
        total: statsRows().length,
        type: typeTitle()
      });
    }
    grid.setAttribute('aria-busy', 'false');
    if (!rows.length) {
      grid.innerHTML = '<p class="collections-status">' + esc(t('no_match')) + '</p>';
      return;
    }
    grid.innerHTML = rows
      .map(function (row, idx) {
        var st = rowState(row);
        var cls = !st.owned ? 'is-unowned' : st.skipLb ? 'lb-0 is-ult-owned' : 'lb-' + st.lb;
        if (st.skipLb) cls += ' col-card--ult';
        var lim = row.is_limited_time
          ? '<div class="bt-limited-topbar col-card-lim" aria-hidden="true">' +
            limitedUrBadgeHtml(limitedWord(), 'tile') +
            '</div>'
          : '';
        var ltCls = row.is_limited_time
          ? state.type === 'supporters'
            ? ' col-card--lt-supporter'
            : ' col-card--lt-unit'
          : '';
        return (
          '<button type="button" class="col-card ' +
          cls +
          ltCls +
          '" data-id="' +
          esc(row.id) +
          '" title="' +
          esc(row.name) +
          ' · ' +
          esc(rowTitleExtra(row, st)) +
          '">' +
          '<div class="col-card-thumb">' +
          lim +
          thumbHtml(row, idx) +
          (st.skipLb ? '' : lbIconsHtml(st.lb)) +
          '</div>' +
          ultAltBadgeHtml(st) +
          '<div class="col-card-name">' +
          esc(row.name) +
          '</div>' +
          '</button>'
        );
      })
      .join('');
  }

  function patchCard(id) {
    var card = document.querySelector('#colGrid .col-card[data-id="' + String(id).replace(/"/g, '') + '"]');
    if (!card) return false;
    var lb = getLb(id);
    card.classList.remove('is-unowned', 'lb-0', 'lb-1', 'lb-2', 'lb-3');
    card.classList.add(lb < 0 ? 'is-unowned' : 'lb-' + lb);
    var nameEl = card.querySelector('.col-card-name');
    var name = nameEl ? nameEl.textContent : '';
    card.title = name + ' · ' + lbTitle(lb);
    var thumb = card.querySelector('.col-card-thumb');
    if (thumb) {
      var icons = thumb.querySelector('.col-card-lb-icons');
      var next = lbIconsHtml(lb);
      if (icons) {
        if (next) icons.outerHTML = next;
        else icons.remove();
      } else if (next) {
        thumb.insertAdjacentHTML('beforeend', next);
      }
    }
    return true;
  }

  function syncSaveFanOptions() {
    var fan = document.getElementById('colSaveFan');
    var opt15 = document.getElementById('colSave15');
    var unitsOnly = state.type !== 'supporters';
    if (opt15) opt15.hidden = !unitsOnly;
    if (fan) fan.classList.toggle('col-save-fan--units-only', unitsOnly);
    if (!unitsOnly && fan && fan.classList.contains('is-open')) {
      setSaveFanOpen(false, true);
    }
  }

  function refresh(opts) {
    opts = opts || {};
    try {
      renderStats();
    } catch (_) {}
    syncSaveFanOptions();
    if (opts.patchId && patchCard(opts.patchId)) {
      syncRoleTabsVisibility();
      return;
    }
    renderGrid();
    syncRoleTabsVisibility();
  }

  function syncRoleTabsVisibility() {
    var tabs = document.getElementById('colRoleTabs');
    if (!tabs) return;
    tabs.style.display = state.type === 'supporters' ? 'none' : '';
  }

  async function fetchJson(url) {
    var attempt = 0;
    var t0 = Date.now();
    while (attempt < 40 && (Date.now() - t0) < 90000) {
      attempt++;
      var r = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (r.status === 503) {
        var body = null;
        try {
          body = await r.json();
        } catch (e) {}
        if (body && (body.error === 'warming_up' || body.status === 'warming_up')) {
          await new Promise(function (res) {
            setTimeout(res, Math.min(2000, 250 * attempt));
          });
          continue;
        }
      }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }
    throw new Error('HTTP 503');
  }

  async function loadCatalog() {
    var status = document.getElementById('colStatus');
    var grid = document.getElementById('colGrid');
    if (status) status.textContent = t('loading');
    if (grid) {
      grid.setAttribute('aria-busy', 'true');
      grid.innerHTML = waveLoaderHtml();
    }
    state.busy = true;
    var lang = encodeURIComponent(state.lang);
    try {
      var data = await fetchJson('/api/collections/catalog?lang=' + lang + '&cv=7');
      state.catalog = {
        units: data.units || [],
        supporters: data.supporters || []
      };
      /* ULT: keep at most one owned form id (…01 or …02); drop LB values on those ids. */
      if (!state.owned.ult_alt) state.owned.ult_alt = {};
      (state.catalog.units || []).forEach(function (row) {
        if (!isUltRow(row)) return;
        var ids = ultVariantIds(row);
        var keep = getUltOwnedId(row);
        ids.forEach(function (vid) {
          if (!keep) {
            setLb(vid, -1);
            delete state.owned.ult_alt[String(vid)];
          } else if (vid === keep) {
            setLb(vid, 0);
            if (variantHasUltAlteration(row, vid)) {
              if (!(String(vid) in state.owned.ult_alt)) state.owned.ult_alt[vid] = 100;
            } else {
              delete state.owned.ult_alt[String(vid)];
            }
          } else {
            setLb(vid, -1);
            delete state.owned.ult_alt[String(vid)];
          }
        });
      });
      saveOwned();
      if (status) {
        status.textContent = t('loaded', {
          units: state.catalog.units.length,
          supporters: state.catalog.supporters.length
        });
        flashSuccessCheck();
      }
      preloadChromeAssets();
    } catch (err) {
      if (status) status.textContent = t('load_fail', { err: err.message || err });
      state.catalog = { units: [], supporters: [] };
    }
    state.busy = false;
    refresh();
    loadCensusStats();
  }

  function preloadChromeAssets() {
    var urls = [
      imgUrl(RARITY_BASE_MAP.UR),
      imgUrl(RARITY_FRAME_MAP.UR),
      imgUrl(TB_SUPPORTER_TB_BASE),
      imgUrl(SUPPORTER_TB_FRAME_MAP.UR.lr),
      imgUrl(SUPPORTER_TB_FRAME_MAP.UR.tb),
      imgUrl(LB_ICONS.None),
      imgUrl(LB_ICONS.Neutral),
      imgUrl(LB_ICONS.Max)
    ];
    urls.forEach(function (u) {
      if (!u) return;
      var im = new Image();
      im.decoding = 'async';
      im.src = u;
    });
  }

  function bind() {
    document.querySelectorAll('.collections-type-tabs button').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('.collections-type-tabs button').forEach(function (b) {
          b.classList.toggle('is-active', b === btn);
          b.setAttribute('aria-selected', b === btn ? 'true' : 'false');
        });
        state.type = btn.getAttribute('data-type') || 'units';
        refresh();
        loadCensusStats();
      });
    });
    function bindUltChip(el) {
      if (!el) return;
      el.addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        toggleIncludeUlt();
      });
    }
    bindUltChip(document.getElementById('colUltChip'));
    bindUltChip(document.getElementById('colUltChipSticky'));
    initPctStickyObserver();
    initCollectionsScrollTopFab();
    document.querySelectorAll('#colRoleTabs button').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('#colRoleTabs button').forEach(function (b) {
          b.classList.toggle('is-active', b === btn);
        });
        state.role = btn.getAttribute('data-role') || 'ALL';
        refresh();
      });
    });
    var search = document.getElementById('colSearch');
    if (search) {
      var tmr = null;
      _ggenBindImeSafeInput(search, function () {
        clearTimeout(tmr);
        tmr = setTimeout(function () {
          state.q = search.value;
          refresh();
        }, 120);
      });
    }
    var langBtn = document.getElementById('colLangBtn');
    if (langBtn) {
      langBtn.addEventListener('click', function (ev) {
        ev.stopPropagation();
        toggleLangDropdown();
      });
    }
    document.querySelectorAll('#colLangDropdown .lang-option').forEach(function (opt) {
      opt.addEventListener('click', function (ev) {
        ev.stopPropagation();
        setLang(opt.getAttribute('data-lang'));
      });
    });
    document.addEventListener('click', function (ev) {
      if (!ev.target.closest('.lang-selector')) closeLangDropdown();
    });

    var grid = document.getElementById('colGrid');
    if (grid) {
      var suppressClickFromLongPress = false;
      grid.addEventListener('click', function (ev) {
        if (suppressClickFromLongPress) {
          suppressClickFromLongPress = false;
          ev.preventDefault();
          ev.stopPropagation();
          return;
        }
        var card = ev.target.closest('.col-card');
        if (!card) return;
        var id = card.getAttribute('data-id');
        var row = findRowByCardId(id);
        if (row && isUltRow(row)) {
          if (ev.target.closest('[data-ult-alt]')) {
            ev.preventDefault();
            ev.stopPropagation();
            var stAlt = rowState(row);
            if (!stAlt.owned || !stAlt.hasUltAlt) return;
            cycleUltAlt(row);
            refresh();
            return;
          }
          /* Shift = force first form owned; Alt = clear all forms */
          if (ev.shiftKey) {
            var idsMax = ultVariantIds(row);
            setUltOwnedId(row, idsMax[0] || null);
            refresh();
            return;
          }
          if (ev.altKey) {
            setUltOwnedId(row, null);
            refresh();
            return;
          }
          cycleUlt(row);
          refresh(); /* portrait may switch …01 ↔ …02 */
          return;
        }
        if (ev.shiftKey) {
          setLb(id, MAX_LB);
          refresh({ patchId: id });
          return;
        }
        if (ev.altKey) {
          setLb(id, -1);
          refresh({ patchId: id });
          return;
        }
        cycleLb(id);
        refresh({ patchId: id });
      });

      /* iOS / touch: long-press → Max LB (or own first Ult form) */
      var longPressTimer = null;
      var longPressCard = null;
      var longPressMoved = false;
      var longPressX = 0;
      var longPressY = 0;
      function clearLongPress() {
        if (longPressTimer) {
          clearTimeout(longPressTimer);
          longPressTimer = null;
        }
        longPressCard = null;
      }
      grid.addEventListener(
        'pointerdown',
        function (ev) {
          if (ev.pointerType === 'mouse' && ev.button !== 0) return;
          var card = ev.target.closest('.col-card');
          if (!card) return;
          if (ev.target.closest('[data-ult-alt]')) return;
          longPressCard = card;
          longPressMoved = false;
          longPressX = ev.clientX || 0;
          longPressY = ev.clientY || 0;
          clearTimeout(longPressTimer);
          longPressTimer = setTimeout(function () {
            if (!longPressCard || longPressMoved) return;
            var id = longPressCard.getAttribute('data-id');
            var row = findRowByCardId(id);
            suppressClickFromLongPress = true;
            if (row && isUltRow(row)) {
              var ids = ultVariantIds(row);
              setUltOwnedId(row, ids[0] || null);
              refresh();
            } else {
              setLb(id, MAX_LB);
              refresh({ patchId: id });
            }
            try {
              if (navigator.vibrate) navigator.vibrate(12);
            } catch (_) {}
            longPressCard = null;
          }, 480);
        },
        { passive: true }
      );
      grid.addEventListener(
        'pointermove',
        function (ev) {
          if (!longPressCard) return;
          var dx = Math.abs((ev.clientX || 0) - longPressX);
          var dy = Math.abs((ev.clientY || 0) - longPressY);
          if (dx + dy > 12) {
            longPressMoved = true;
            clearLongPress();
          }
        },
        { passive: true }
      );
      grid.addEventListener('pointerup', clearLongPress, { passive: true });
      grid.addEventListener('pointercancel', clearLongPress, { passive: true });
      grid.addEventListener(
        'contextmenu',
        function (ev) {
          if (ev.target.closest('.col-card')) ev.preventDefault();
        },
        { passive: false }
      );
    }

    function parsePasteIds(raw) {
      var out = [];
      var seen = Object.create(null);
      String(raw || '')
        .split(/[^0-9]+/)
        .forEach(function (tok) {
          if (!tok || tok.length < 7) return;
          if (seen[tok]) return;
          seen[tok] = 1;
          out.push(tok);
        });
      return out;
    }

    function applyPasteIds(ids, lb) {
      var catalog = activeList();
      var byId = Object.create(null);
      catalog.forEach(function (row) {
        if (isUltRow(row)) {
          ultVariantIds(row).forEach(function (vid) {
            byId[vid] = row;
          });
          byId[String(row.id)] = row;
        } else {
          byId[String(row.id)] = row;
        }
      });
      var n = 0;
      var miss = 0;
      ids.forEach(function (id) {
        var row = byId[id];
        if (!row) {
          miss += 1;
          return;
        }
        if (isUltRow(row)) {
          var vids = ultVariantIds(row);
          var pick = vids.indexOf(id) >= 0 ? id : vids[0] || null;
          setUltOwnedId(row, pick);
        } else {
          setLb(row.id, lb);
        }
        n += 1;
      });
      if (n) saveOwned();
      return { n: n, miss: miss };
    }

    var pasteBtn = document.getElementById('colPasteIds');
    var pasteDlg = document.getElementById('colPasteDialog');
    var pasteForm = document.getElementById('colPasteForm');
    var pasteArea = document.getElementById('colPasteArea');
    var pasteLb = document.getElementById('colPasteLb');
    var pasteStatus = document.getElementById('colPasteStatus');
    if (pasteBtn && pasteDlg) {
      pasteBtn.addEventListener('click', function () {
        if (pasteStatus) {
          pasteStatus.hidden = true;
          pasteStatus.textContent = '';
        }
        if (pasteArea) pasteArea.value = '';
        if (typeof pasteDlg.showModal === 'function') pasteDlg.showModal();
        else pasteDlg.setAttribute('open', '');
        if (pasteArea) pasteArea.focus();
      });
    }
    if (pasteForm && pasteDlg) {
      pasteForm.addEventListener('submit', function (ev) {
        var submitter = ev.submitter || document.activeElement;
        var val = submitter && submitter.value ? submitter.value : 'cancel';
        if (val === 'cancel') {
          if (typeof pasteDlg.close === 'function') pasteDlg.close();
          else pasteDlg.removeAttribute('open');
          return;
        }
        ev.preventDefault();
        var ids = parsePasteIds(pasteArea && pasteArea.value);
        var lb = pasteLb ? parseInt(pasteLb.value, 10) : 0;
        if (Number.isNaN(lb)) lb = 0;
        var res = applyPasteIds(ids, lb);
        if (pasteStatus) {
          pasteStatus.hidden = false;
          pasteStatus.textContent =
            res.n > 0
              ? t('paste_ok').replace('{n}', String(res.n)).replace('{miss}', String(res.miss))
              : t('paste_none');
        }
        if (res.n) {
          refresh();
          if (typeof pasteDlg.close === 'function') pasteDlg.close();
          else pasteDlg.removeAttribute('open');
        }
      });
    }

    var ownVis = document.getElementById('colOwnVisible');
    if (ownVis) {
      ownVis.addEventListener('click', function () {
        filteredList().forEach(function (row) {
          if (isUltRow(row)) {
            var ids = ultVariantIds(row);
            setUltOwnedId(row, ids[0] || null);
          } else {
            setLb(row.id, 0);
          }
        });
        saveOwned();
        refresh();
      });
    }
    var maxVis = document.getElementById('colMaxVisible');
    if (maxVis) {
      maxVis.addEventListener('click', function () {
        filteredList().forEach(function (row) {
          /* ULT has no Limit Break — leave ULT cards unchanged on Max LB. */
          if (isUltRow(row)) return;
          setLb(row.id, MAX_LB);
        });
        saveOwned();
        refresh();
      });
    }
    var selLim = document.getElementById('colSelectLimited');
    if (selLim) {
      selLim.addEventListener('click', function () {
        var limited = activeList().filter(function (row) {
          return !!row.is_limited_time;
        });
        if (!limited.length) return;
        var allOwned = limited.every(function (row) {
          return rowState(row).owned;
        });
        limited.forEach(function (row) {
          if (isUltRow(row)) {
            var ids = ultVariantIds(row);
            setUltOwnedId(row, allOwned ? null : ids[0] || null);
          } else {
            setLb(row.id, allOwned ? -1 : 0);
          }
        });
        saveOwned();
        refresh();
      });
    }
    var clearAll = document.getElementById('colClearAll');
    if (clearAll) {
      clearAll.addEventListener('click', function () {
        if (!window.confirm(t('reset_confirm', { type: typeTitle() }))) return;
        state.owned[state.type] = {};
        if (state.type === 'units') state.owned.ult_alt = {};
        saveOwned();
        refresh();
      });
    }

    var saveFan = document.getElementById('colSaveFan');
    var saveBtn = document.getElementById('colSaveImage');
    if (saveBtn && saveFan) {
      saveBtn.addEventListener('click', function (ev) {
        ev.stopPropagation();
        /* Supporters: Regular only until 1.5 supporter layout is designed */
        if (state.type === 'supporters') {
          setSaveFanOpen(false, true);
          saveAsImage(saveBtn, 'regular');
          return;
        }
        var open = !saveFan.classList.contains('is-open');
        setSaveFanOpen(open);
      });
      saveFan.querySelectorAll('.col-save-fan-item').forEach(function (item) {
        item.addEventListener('click', function (ev) {
          ev.stopPropagation();
          var mode = item.getAttribute('data-save-mode') || 'regular';
          if (mode === '15' && state.type === 'supporters') mode = 'regular';
          setSaveFanOpen(false, true);
          saveAsImage(saveBtn, mode);
        });
      });
      document.addEventListener('click', function (ev) {
        if (!saveFan.classList.contains('is-open')) return;
        if (saveFan.contains(ev.target)) return;
        setSaveFanOpen(false);
      });
      document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape') setSaveFanOpen(false);
      });
    }

    var copyCodeBtn = document.getElementById('colCopyShareCode');
    if (copyCodeBtn) {
      copyCodeBtn.addEventListener('click', function () {
        copyShareCode(copyCodeBtn);
      });
    }
    var importCodeBtn = document.getElementById('colImportShareCode');
    if (importCodeBtn) {
      importCodeBtn.addEventListener('click', function () {
        importShareCode();
      });
    }
    var codeInputEl = document.getElementById('colShareCode');
    if (codeInputEl) {
      codeInputEl.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') {
          ev.preventDefault();
          importShareCode();
        }
      });
    }

    var shareBtn = document.getElementById('colShareX');
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        shareOnX(shareBtn);
      });
    }
    var nameInput = document.getElementById('colUsername');
    if (nameInput) {
      nameInput.value = loadUsername();
      nameInput.addEventListener('change', function () {
        saveUsername(nameInput.value);
      });
      nameInput.addEventListener('blur', function () {
        saveUsername(nameInput.value);
      });
    }
    var closePrev = document.getElementById('colClosePreview');
    if (closePrev) {
      closePrev.addEventListener('click', function () {
        closePreviewModal();
      });
    }
    var modal = document.getElementById('colPreviewModal');
    if (modal) {
      modal.addEventListener('click', function (ev) {
        if (ev.target === modal) closePreviewModal();
      });
    }
    wireCensusUi();
    wireSaveSlots();
    renderSaveSlots();
  }

  function siteUrl() {
    try {
      return window.location.origin + '/collections';
    } catch (_) {
      return 'https://ggendb.up.railway.app/collections';
    }
  }

  var _imgCache = Object.create(null);

  function loadImage(src) {
    if (!src) return Promise.resolve(null);
    var key = String(src);
    if (Object.prototype.hasOwnProperty.call(_imgCache, key)) {
      return _imgCache[key];
    }
    _imgCache[key] = new Promise(function (resolve) {
      var img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = function () {
        resolve(img);
      };
      img.onerror = function () {
        resolve(null);
      };
      img.src = key;
    });
    return _imgCache[key];
  }

  function prefetchShareAssets() {
    var paths = SHARE_SCENE_BGS.concat([
      '/static/images/UI/IMG_Common_Logo_ETERNALBASE.webp',
      TYPE_ICON_UNIT_FILL,
      TYPE_ICON_SUPP_FILL,
      STAT_ICON_OWNED,
      STAT_ICON_LB_MAX,
      ROLE_ICON['1'],
      ROLE_ICON['3'],
      ROLE_ICON['2'],
      SKILL_ICON_HP,
      SKILL_ICON_EN,
      SKILL_ICON_HYBRID,
      LB_ICONS.None,
      LB_ICONS.Neutral,
      LB_ICONS.Max,
      RARITY_BASE_MAP.UR,
      RARITY_FRAME_MAP.UR,
      TB_SUPPORTER_TB_BASE,
      SUPPORTER_TB_FRAME_MAP.UR.lr,
      SUPPORTER_TB_FRAME_MAP.UR.tb,
      '/static/images/UI/UI_Common_MenuIcon_Language.webp'
    ]);
    for (var i = 0; i < paths.length; i++) {
      try {
        loadImage(imgUrl(paths[i]));
      } catch (_) {}
    }
    try {
      prefetchJourneyArts();
    } catch (_) {}
    /* Warm list thumbs for export — same assets as live grid (already CDN-cached). */
    try {
      var rows = activeList();
      var lim = Math.min(rows.length, 64);
      for (var ti = 0; ti < lim; ti++) {
        var u = rows[ti] && (rows[ti].thum || rows[ti].art);
        if (u) loadImage(imgUrl(u));
      }
    } catch (_) {}
  }

  function lbBorderColor(lb) {
    if (lb < 0) return '#26323f';
    if (lb === 0) return '#3a4d63';
    if (lb === 1) return 'rgba(74,144,217,0.85)';
    if (lb === 2) return 'rgba(46,213,115,0.75)';
    return 'rgba(255,215,0,0.85)';
  }

  function drawRoundRect(ctx, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function isCjkUiLang() {
    var L = String(state.lang || '').toUpperCase();
    return L === 'JA' || L === 'JP' || L === 'TW' || L === 'HK';
  }

  var GGEN_TEKO_FAM = 'GgenTeko';

  /**
   * Canvas text for share/save images.
   * EN Teko sizes are the layout golden standard — CJK uses the same px (no 1.12 inflate)
   * so title / possession / cards keep EN spacing and do not overlap.
   */
  function uiCanvasFont(sizePx, weight) {
    var px = Number(sizePx) || 14;
    if (isCjkUiLang()) {
      var w = weight || 'bold';
      var fam =
        '"ShinGoPr6DeBold","UDShinGoStdTCMed","Noto Sans JP","Microsoft JhengHei","Yu Gothic UI","Yu Gothic","PingFang TC",sans-serif';
      return w + ' ' + px + 'px ' + fam;
    }
    var tw = String(weight || '600');
    if (tw === 'bold' || tw === '700' || tw === '800' || tw === '900') tw = '700';
    else if (tw === 'normal' || tw === '400') tw = '500';
    else if (tw === '600' || tw === '500') tw = tw;
    else tw = '600';
    return tw + ' ' + px + 'px "' + GGEN_TEKO_FAM + '", Teko, sans-serif';
  }

  /** Line box height for stacking share text (CJK needs slightly more leading). */
  function shareTextLineH(sizePx) {
    var px = Number(sizePx) || 14;
    return Math.ceil(px * (isCjkUiLang() ? 1.3 : 1.08));
  }

  function shareFitText(ctx, text, maxW) {
    var s = String(text == null ? '' : text);
    if (!s || !(maxW > 8)) return s;
    if (ctx.measureText(s).width <= maxW) return s;
    var ell = '…';
    while (s.length > 1 && ctx.measureText(s + ell).width > maxW) s = s.slice(0, -1);
    return s ? s + ell : '';
  }

  /**
   * Load Teko via FontFace under a unique family name so canvas never silently
   * falls back when Google Fonts CSS is print/disabled or unfinished.
   */
  async function ensureTekoForCanvas() {
    if (window.__ggenTekoCanvasOk) return true;
    if (typeof FontFace === 'undefined' || !document.fonts) return false;
    try {
      var faces = [
        new FontFace(GGEN_TEKO_FAM, "url('/static/font/Teko-SemiBold.ttf') format('truetype')", {
          style: 'normal',
          weight: '500'
        }),
        new FontFace(GGEN_TEKO_FAM, "url('/static/font/Teko-SemiBold.ttf') format('truetype')", {
          style: 'normal',
          weight: '600'
        }),
        new FontFace(GGEN_TEKO_FAM, "url('/static/font/Teko-Bold.ttf') format('truetype')", {
          style: 'normal',
          weight: '700'
        })
      ];
      var loaded = await Promise.all(
        faces.map(function (f) {
          return f.load();
        })
      );
      loaded.forEach(function (f) {
        document.fonts.add(f);
      });
      await Promise.all([
        document.fonts.load('600 13px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('600 16px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('600 26px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('600 32px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('600 42px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('700 20px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('700 32px "' + GGEN_TEKO_FAM + '"'),
        document.fonts.load('700 42px "' + GGEN_TEKO_FAM + '"')
      ]);
      /* Width probe — Teko is much narrower than system sans for the same string */
      var probe = document.createElement('canvas').getContext('2d');
      probe.font = '600 32px "' + GGEN_TEKO_FAM + '", monospace';
      var wTeko = probe.measureText('COLLECTIONS').width;
      probe.font = '600 32px Arial, sans-serif';
      var wArial = probe.measureText('COLLECTIONS').width;
      window.__ggenTekoCanvasOk = wTeko > 0 && Math.abs(wTeko - wArial) > 8;
      return !!window.__ggenTekoCanvasOk;
    } catch (_) {
      window.__ggenTekoCanvasOk = false;
      return false;
    }
  }

  function art15ChamferPath(c, x, y, w, h) {
    var cut = Math.min(w, h) * 0.1;
    c.beginPath();
    c.moveTo(x + cut, y);
    c.lineTo(x + w, y);
    c.lineTo(x + w, y + h - cut);
    c.lineTo(x + w - cut, y + h);
    c.lineTo(x, y + h);
    c.lineTo(x, y + cut);
    c.closePath();
  }

  /** Procedural 1.5 anniversary cell backdrop (subtle hex + cyan wash). */
  function buildArt15CellBg(w, h) {
    var tile = document.createElement('canvas');
    tile.width = Math.max(1, Math.ceil(w));
    tile.height = Math.max(1, Math.ceil(h));
    var g = tile.getContext('2d');
    g.fillStyle = '#060910';
    g.fillRect(0, 0, w, h);

    var glow = g.createRadialGradient(
      w * 0.35,
      h * 0.4,
      2,
      w * 0.4,
      h * 0.48,
      Math.max(w, h) * 0.7
    );
    glow.addColorStop(0, 'rgba(0,217,255,0.1)');
    glow.addColorStop(0.5, 'rgba(0,140,255,0.035)');
    glow.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = glow;
    g.fillRect(0, 0, w, h);

    var r = Math.min(w, h) * 0.13;
    var dx = r * Math.sqrt(3);
    var dy = r * 1.5;
    g.lineWidth = Math.max(0.6, r * 0.045);
    var row = 0;
    for (var cy = -r; cy < h + r; cy += dy, row++) {
      var ox = (row % 2) * (dx * 0.5);
      for (var cx = -r + ox; cx < w + r; cx += dx) {
        var dist = Math.hypot(cx - w * 0.35, cy - h * 0.45) / Math.max(w, h);
        var a = Math.max(0.04, 0.16 - dist * 0.22);
        g.strokeStyle = 'rgba(0,217,255,' + a.toFixed(3) + ')';
        g.beginPath();
        for (var i = 0; i < 6; i++) {
          var ang = (Math.PI / 3) * i - Math.PI / 6;
          var px = cx + r * Math.cos(ang);
          var py = cy + r * Math.sin(ang);
          if (i === 0) g.moveTo(px, py);
          else g.lineTo(px, py);
        }
        g.closePath();
        g.stroke();
      }
    }

    /* Tiny flecks — keep quiet so art stays primary */
    g.fillStyle = 'rgba(122,240,255,0.35)';
    var sparks = [
      [0.16, 0.2, 0.7],
      [0.78, 0.16, 0.55],
      [0.88, 0.58, 0.6]
    ];
    for (var s = 0; s < sparks.length; s++) {
      g.beginPath();
      g.arc(sparks[s][0] * w, sparks[s][1] * h, sparks[s][2], 0, Math.PI * 2);
      g.fill();
    }

    return tile;
  }

  /** Match HUD gauge: ring + type icon with drop-shadow, icon slightly over ring. */
  function drawPossessionEmblem(ctx, cx, cy, size, pct, complete, perfect, iconImg) {
    var outer = size / 2;
    var trackR = outer * 0.82;
    var stroke = Math.max(5, size * 0.055);
    var p = Math.max(0, Math.min(100, Number(pct) || 0)) / 100;

    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, trackR * 0.72, 0, Math.PI * 2);
    var soft = ctx.createRadialGradient(cx, cy, 4, cx, cy, trackR);
    soft.addColorStop(0, complete ? 'rgba(255,215,0,0.16)' : 'rgba(0,212,255,0.14)');
    soft.addColorStop(0.55, complete ? 'rgba(255,215,0,0.04)' : 'rgba(0,212,255,0.04)');
    soft.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = soft;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(cx, cy, trackR, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(255,255,255,0.12)';
    ctx.lineWidth = stroke;
    ctx.stroke();

    if (p > 0) {
      var start = -Math.PI / 2;
      var end = start + Math.PI * 2 * p;
      var grad = ctx.createLinearGradient(cx - outer, cy - outer, cx + outer, cy + outer);
      if (perfect || complete) {
        grad.addColorStop(0, '#fff4c2');
        grad.addColorStop(0.45, '#ffd700');
        grad.addColorStop(1, '#00d4ff');
      } else {
        grad.addColorStop(0, '#7af0ff');
        grad.addColorStop(0.55, '#00d4ff');
        grad.addColorStop(1, '#4a90d9');
      }
      ctx.beginPath();
      ctx.arc(cx, cy, trackR, start, end);
      ctx.strokeStyle = grad;
      ctx.lineWidth = perfect ? stroke + 1 : stroke;
      ctx.lineCap = 'round';
      ctx.shadowColor = complete ? 'rgba(255,215,0,0.35)' : 'rgba(0,212,255,0.35)';
      ctx.shadowBlur = 10;
      ctx.stroke();
      ctx.shadowBlur = 0;
    }

    if (iconImg) {
      var innerClear = (trackR - stroke * 0.5) * 2;
      var iconBox = innerClear * 1.02;
      var iw = iconImg.naturalWidth || iconImg.width || iconBox;
      var ih = iconImg.naturalHeight || iconImg.height || iconBox;
      if (!iw || !ih) {
        iw = iconBox;
        ih = iconBox;
      }
      /* object-fit: contain — never squash non-square motif art */
      var fit = Math.min(iconBox / iw, iconBox / ih);
      var dw = iw * fit;
      var dh = ih * fit;
      var ix = cx - dw / 2;
      var iy = cy - dh / 2;
      ctx.shadowColor = 'rgba(0,0,0,0.55)';
      ctx.shadowBlur = 16;
      ctx.shadowOffsetX = 0;
      ctx.shadowOffsetY = 5;
      ctx.drawImage(iconImg, ix, iy, dw, dh);
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;
    }
    ctx.restore();
  }

  /** Possession % digits always Teko — matches EN share layout in every locale. */
  function pctShareFont(sizePx, weight) {
    var px = Number(sizePx) || 58;
    var tw = String(weight || '700');
    if (tw === 'bold' || tw === '800' || tw === '900') tw = '700';
    else if (tw === 'normal' || tw === '400') tw = '500';
    else if (tw === '600' || tw === '500' || tw === '700') tw = tw;
    else tw = '700';
    return tw + ' ' + px + 'px "' + GGEN_TEKO_FAM + '", Teko, sans-serif';
  }

  function sharePossessionLabelText() {
    var label = t('possession') + ' · ' + typeTitle();
    if (!isCjkUiLang()) label = String(label || '').toUpperCase();
    return label;
  }

  function shareUltChipOpts(iconImg) {
    if (state.type !== 'units') return { show: false };
    return {
      show: true,
      include: !!state.includeUlt,
      label: state.includeUlt ? t('ult_incl') : t('ult_excl'),
      icon: iconImg || null
    };
  }

  function measureSharePossessionHead(ctx, pctStr, complete, perfect, numSizeOpt, maxWOpt, ultOpts) {
    var padX = 14;
    var padY = 12;
    var gap = 6;
    var numSize = numSizeOpt || 58;
    var pctSize = Math.round(numSize * 0.5);
    var labelSize = 13;
    var innerMax = maxWOpt > 40 ? maxWOpt - padX * 2 : 0;
    var h = padY;
    ctx.font = pctShareFont(numSize, '800');
    var numW = ctx.measureText(pctStr).width;
    ctx.font = pctShareFont(pctSize, '800');
    var pctW = ctx.measureText('%').width;
    var row1W = numW + 3 + pctW;
    h += numSize + gap;
    ctx.font = uiCanvasFont(labelSize, 'bold');
    var label = shareFitText(ctx, sharePossessionLabelText(), innerMax || 9999);
    var labelW = ctx.measureText(label).width;
    h += shareTextLineH(labelSize) + 6;
    var ultChipW = 0;
    if (ultOpts && ultOpts.show) {
      ctx.font = uiCanvasFont(10, 'bold');
      var ultLab = shareFitText(ctx, ultOpts.label || '', innerMax || 9999);
      ultChipW = Math.min(
        innerMax || 9999,
        Math.max(72, 5 + 16 + 5 + ctx.measureText(ultLab).width + 10)
      );
      h += 22 + 4;
    }
    var badgeW = 0;
    if (complete) {
      ctx.font = uiCanvasFont(11, 'bold');
      var badge = perfect ? t('complete_max') : t('complete');
      badge = shareFitText(ctx, badge, innerMax || 9999);
      badgeW = Math.min(
        innerMax || 9999,
        Math.max(perfect ? 128 : 80, ctx.measureText(badge).width + 22)
      );
      h += 20 + 4;
      if (perfect) {
        var subBadge = t('complete') + ' · ' + t('report_max_lb');
        subBadge = shareFitText(ctx, subBadge, innerMax || 9999);
        badgeW = Math.max(
          badgeW,
          Math.min(innerMax || 9999, Math.max(150, ctx.measureText(subBadge).width + 18))
        );
        h += shareTextLineH(10) + 6;
      }
    }
    var w = Math.max(row1W, labelW, ultChipW, badgeW) + padX * 2;
    if (maxWOpt > 40) w = Math.min(w, maxWOpt);
    return {
      w: w,
      h: h + padY - 2,
      numSize: numSize,
      label: label,
      ultOpts: ultOpts || null
    };
  }

  /**
   * Title stack for share images — EN vertical rhythm; CJK shrinks/fits instead of overlapping.
   * Returns { h, titleSize, titleStr, brand }.
   */
  function measureShareReportTitleBlock(ctx, maxTextW, playerName) {
    var cjk = isCjkUiLang();
    var titleStr = cjk ? t('report_title') : String(t('report_title') || '').toUpperCase();
    var titleSize = 32;
    ctx.font = uiCanvasFont(titleSize, '600');
    while (titleSize > 18 && maxTextW > 40 && ctx.measureText(titleStr).width > maxTextW) {
      titleSize -= 1;
      ctx.font = uiCanvasFont(titleSize, '600');
    }
    ctx.font = uiCanvasFont(14, '600');
    var brand = shareFitText(ctx, t('brand_line'), maxTextW);
    /* EN reference: title@+2, brand@+38, name@+58, type@+80 → bottom ~96/110 */
    var h = 2;
    h += shareTextLineH(titleSize) + 4;
    h += shareTextLineH(14) + 6;
    if (playerName) {
      h += shareTextLineH(18) + 4;
      h += shareTextLineH(16);
    } else {
      h += shareTextLineH(16);
    }
    h += 10;
    var minH = playerName ? 110 : 96;
    return {
      h: Math.max(minH, h),
      titleSize: titleSize,
      titleStr: titleStr,
      brand: brand
    };
  }

  function drawShareReportTitleBlock(ctx, textX, pad, maxTextW, playerName, measured) {
    var m = measured || measureShareReportTitleBlock(ctx, maxTextW, playerName);
    var y = pad + 2;
    ctx.textBaseline = 'top';
    ctx.textAlign = 'left';
    ctx.fillStyle = '#f0f2f7';
    ctx.font = uiCanvasFont(m.titleSize, '600');
    ctx.fillText(m.titleStr, textX, y);
    y += shareTextLineH(m.titleSize) + 4;
    ctx.fillStyle = '#7af0ff';
    ctx.font = uiCanvasFont(14, '600');
    ctx.fillText(m.brand, textX, y);
    y += shareTextLineH(14) + 6;
    if (playerName) {
      ctx.fillStyle = '#ffd700';
      ctx.font = uiCanvasFont(18, '600');
      ctx.fillText(shareFitText(ctx, playerName, maxTextW), textX, y);
      y += shareTextLineH(18) + 4;
    }
    ctx.fillStyle = '#00d9ff';
    ctx.font = uiCanvasFont(16, '600');
    ctx.fillText(shareFitText(ctx, 'UR ' + typeTitle(), maxTextW), textX, y);
    return pad + m.h;
  }

  /**
   * Draw compact Possession % block like the live HUD head.
   * Returns { w, h } of the painted content box.
   */
  function drawSharePossessionHead(ctx, x, y, pctStr, complete, perfect, numSizeOpt, maxWOpt, ultOpts) {
    var padX = 14;
    var padY = 12;
    var gap = 6;
    var numSize = numSizeOpt || 58;
    var pctSize = Math.round(numSize * 0.5);
    var labelSize = 13;
    var innerMax = maxWOpt > 40 ? maxWOpt - padX * 2 : 0;
    var box = measureSharePossessionHead(ctx, pctStr, complete, perfect, numSize, maxWOpt, ultOpts);
    var contentW = box.w;
    var contentH = box.h;

    var border =
      perfect
        ? 'rgba(255,215,0,0.45)'
        : complete
          ? 'rgba(255,215,0,0.28)'
          : 'rgba(42,54,84,0.95)';

    drawRoundRect(ctx, x, y, contentW, contentH, 10);
    ctx.fillStyle = '#1a2236';
    ctx.fill();
    var soft = ctx.createRadialGradient(
      x + contentW * 0.35,
      y + contentH,
      4,
      x + contentW * 0.35,
      y + contentH,
      contentH * 1.2
    );
    soft.addColorStop(0, complete ? 'rgba(255,215,0,0.08)' : 'rgba(0,212,255,0.07)');
    soft.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = soft;
    ctx.fill();
    ctx.strokeStyle = border;
    ctx.lineWidth = 1;
    ctx.stroke();

    /* Corner brackets — live .collections-gauge::before/::after */
    ctx.strokeStyle = complete ? 'rgba(255,215,0,0.55)' : 'rgba(0,212,255,0.55)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x + 6, y + 16);
    ctx.lineTo(x + 6, y + 6);
    ctx.lineTo(x + 16, y + 6);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x + contentW - 16, y + 6);
    ctx.lineTo(x + contentW - 6, y + 6);
    ctx.lineTo(x + contentW - 6, y + 16);
    ctx.stroke();

    var cursorY = y + padY;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';

    var numColor = perfect ? '#ffe566' : complete ? '#ffd700' : '#f0f2f7';
    var pctColor = perfect ? '#ffd700' : complete ? '#7af0ff' : '#00d4ff';
    ctx.fillStyle = numColor;
    ctx.font = pctShareFont(numSize, '800');
    ctx.fillText(pctStr, x + padX, cursorY);
    var numW = ctx.measureText(pctStr).width;
    ctx.fillStyle = pctColor;
    ctx.font = pctShareFont(pctSize, '800');
    ctx.fillText('%', x + padX + numW + 2, cursorY + Math.round(numSize * 0.42));
    cursorY += numSize + gap;

    ctx.fillStyle = '#8494ae';
    ctx.font = uiCanvasFont(labelSize, 'bold');
    var label =
      box.label || shareFitText(ctx, sharePossessionLabelText(), innerMax || contentW - padX * 2);
    ctx.fillText(label, x + padX, cursorY);
    cursorY += shareTextLineH(labelSize) + 6;

    if (ultOpts && ultOpts.show) {
      ctx.font = uiCanvasFont(10, 'bold');
      var ultLab = shareFitText(ctx, ultOpts.label || '', innerMax || contentW - padX * 2);
      var iconSz = 16;
      var chipPadL = 5;
      var chipPadR = 10;
      var chipGap = 5;
      var chipH = 20;
      var chipW = Math.min(
        innerMax || contentW - padX * 2,
        Math.max(72, chipPadL + iconSz + chipGap + ctx.measureText(ultLab).width + chipPadR)
      );
      var cx = x + padX;
      var cy = cursorY;
      var ultOn = !!ultOpts.include;
      drawRoundRect(ctx, cx, cy, chipW, chipH, 999);
      ctx.fillStyle = ultOn ? 'rgba(0,212,255,0.16)' : 'rgba(20,28,44,0.92)';
      ctx.fill();
      ctx.strokeStyle = ultOn ? 'rgba(0,212,255,0.55)' : 'rgba(132,148,174,0.45)';
      ctx.lineWidth = 1;
      ctx.stroke();
      var icon = ultOpts.icon;
      var ix = cx + chipPadL;
      var iy = cy + (chipH - iconSz) / 2;
      if (icon && icon.width) {
        ctx.save();
        if (!ultOn) ctx.globalAlpha = 0.45;
        ctx.drawImage(icon, ix, iy, iconSz, iconSz);
        ctx.restore();
      }
      ctx.fillStyle = ultOn ? '#7af0ff' : '#8494ae';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(ultLab, ix + iconSz + chipGap, cy + chipH / 2 + 0.5);
      ctx.textBaseline = 'top';
      cursorY += chipH + 4;
    }

    if (complete) {
      var badge = perfect ? t('complete_max') : t('complete');
      ctx.font = uiCanvasFont(10, 'bold');
      badge = shareFitText(ctx, badge, innerMax || contentW - padX * 2);
      var badgeW = Math.min(
        innerMax || contentW - padX * 2,
        Math.max(perfect ? 118 : 72, ctx.measureText(badge).width + 20)
      );
      var badgeH = 18;
      var bx = x + padX;
      var by = cursorY;
      var badgeGrad = ctx.createLinearGradient(bx, by, bx + badgeW, by);
      if (perfect) {
        badgeGrad.addColorStop(0, '#fff4c2');
        badgeGrad.addColorStop(0.35, '#ffd700');
        badgeGrad.addColorStop(0.7, '#f0a500');
        badgeGrad.addColorStop(1, '#7af0ff');
      } else {
        badgeGrad.addColorStop(0, '#ffe08a');
        badgeGrad.addColorStop(0.45, '#ffd700');
        badgeGrad.addColorStop(1, '#00d4ff');
      }
      drawRoundRect(ctx, bx, by, badgeW, badgeH, 999);
      ctx.fillStyle = badgeGrad;
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,215,0,0.65)';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = '#1a1400';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(badge, bx + badgeW / 2, by + badgeH / 2 + 0.5);
      ctx.textAlign = 'left';
      ctx.textBaseline = 'top';
      cursorY += badgeH + 4;

      if (perfect) {
        var subBadge = t('complete') + ' · ' + t('report_max_lb');
        ctx.font = uiCanvasFont(10, 'bold');
        subBadge = shareFitText(ctx, subBadge, innerMax || contentW - padX * 2);
        var sbw = Math.min(
          innerMax || contentW - padX * 2,
          Math.max(140, ctx.measureText(subBadge).width + 16)
        );
        var sbh = Math.max(16, shareTextLineH(10));
        drawRoundRect(ctx, bx, cursorY, sbw, sbh, 8);
        ctx.fillStyle = 'rgba(15,23,42,0.92)';
        ctx.fill();
        ctx.strokeStyle = 'rgba(255,215,0,0.55)';
        ctx.stroke();
        ctx.fillStyle = '#ffd700';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(subBadge, bx + sbw / 2, cursorY + sbh / 2);
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
      }
    }

    return box;
  }

  /** Match HUD `.collections-stat` cards on the share/save canvas. */
  function drawShareStatBar(ctx, x, barY, barW, barH, pct, tone) {
    drawRoundRect(ctx, x, barY, barW, barH, 4);
    ctx.fillStyle = 'rgba(0,0,0,0.4)';
    ctx.fill();
    var fillW = Math.max(0, Math.min(barW, (barW * (Number(pct) || 0)) / 100));
    if (fillW <= 0.5) return;
    var barGrad = ctx.createLinearGradient(x, barY, x + barW, barY);
    if (tone === 'accent') {
      barGrad.addColorStop(0, 'rgba(0,180,220,0.55)');
      barGrad.addColorStop(0.6, '#00d4ff');
      barGrad.addColorStop(1, '#7af0ff');
    } else if (tone === 'gold') {
      barGrad.addColorStop(0, 'rgba(184,149,74,0.7)');
      barGrad.addColorStop(0.55, '#ffd700');
      barGrad.addColorStop(1, '#ffe08a');
    } else if (tone === 'orange') {
      barGrad.addColorStop(0, 'rgba(255,120,40,0.55)');
      barGrad.addColorStop(0.6, '#ff9500');
      barGrad.addColorStop(1, '#ffc078');
    } else if (tone === 'role-1') {
      barGrad.addColorStop(0, 'rgba(185,28,28,0.65)');
      barGrad.addColorStop(0.55, '#dc2626');
      barGrad.addColorStop(1, '#f87171');
    } else if (tone === 'role-3') {
      barGrad.addColorStop(0, 'rgba(202,138,4,0.7)');
      barGrad.addColorStop(0.55, '#fde047');
      barGrad.addColorStop(1, '#fef08a');
    } else if (tone === 'role-2') {
      barGrad.addColorStop(0, 'rgba(37,99,235,0.65)');
      barGrad.addColorStop(0.55, '#3b82f6');
      barGrad.addColorStop(1, '#93c5fd');
    } else if (tone === 'skill-hp') {
      barGrad.addColorStop(0, 'rgba(16,185,129,0.55)');
      barGrad.addColorStop(0.55, '#34d399');
      barGrad.addColorStop(1, '#6ee7b7');
    } else if (tone === 'skill-en') {
      barGrad.addColorStop(0, 'rgba(202,138,4,0.7)');
      barGrad.addColorStop(0.55, '#facc15');
      barGrad.addColorStop(1, '#fef08a');
    } else if (tone === 'skill-hybrid') {
      barGrad.addColorStop(0, 'rgba(147,51,234,0.55)');
      barGrad.addColorStop(0.55, '#a855f7');
      barGrad.addColorStop(1, '#d8b4fe');
    } else {
      barGrad.addColorStop(0, 'rgba(176,190,210,0.55)');
      barGrad.addColorStop(1, 'rgba(240,242,247,0.92)');
    }
    drawRoundRect(ctx, x, barY, fillW, barH, 4);
    ctx.fillStyle = barGrad;
    ctx.fill();
  }

  function drawShareStatHalf(ctx, x, y, w, h, half, imgs, numColor, tone) {
    var padX = 8;
    var leadX = x + padX;
    var leadY = y + 12;
    var labelX = leadX;
    var si;
    if (half.lead === 'max_lb' && imgs.maxLb) {
      for (si = 0; si < 3; si++) {
        ctx.drawImage(imgs.maxLb, leadX + si * 13, leadY, 13, 13);
      }
      labelX = leadX + 3 * 13 + 4;
    } else if (half.lead === 'lb_progress' && (imgs.lbNeutral || imgs.maxLb)) {
      var neu = imgs.lbNeutral || imgs.maxLb;
      for (si = 0; si < 3; si++) {
        ctx.drawImage(neu, leadX + si * 13, leadY, 13, 13);
      }
      labelX = leadX + 3 * 13 + 4;
    }
    ctx.fillStyle = '#8494ae';
    ctx.font = uiCanvasFont(12, '600');
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    var labelMax = w - (labelX - x) - padX;
    var label = String(half.label || '');
    if (!isCjkUiLang()) label = label.toUpperCase();
    label = shareFitText(ctx, label, labelMax);
    ctx.fillText(label, labelX, leadY + 1);

    var nStr = String(half.n);
    var dStr = ' / ' + half.d;
    ctx.font = uiCanvasFont(22, '600');
    ctx.fillStyle = numColor;
    ctx.fillText(nStr, x + padX, y + 38);
    var nW = ctx.measureText(nStr).width;
    ctx.font = uiCanvasFont(14, '600');
    ctx.fillStyle = '#8494ae';
    ctx.fillText(dStr, x + padX + nW, y + 43);

    drawShareStatBar(ctx, x + padX, y + h - 18, w - padX * 2, 8, half.pct, tone);
  }

  function drawShareLimitedBadge(ctx, x, y, img, text, targetW) {
    /* Match live HUD `.limited-ur-badge--chip` — official parallelogram plate + label. */
    var tw = targetW || 108;
    var lim = String(text || limitedWord());
    if (!isCjkUiLang()) lim = lim.toUpperCase();
    var th = 22;
    if (img && img.naturalWidth) {
      th = Math.max(18, Math.round((tw * img.naturalHeight) / img.naturalWidth));
      ctx.drawImage(img, x, y, tw, th);
    } else {
      var fallback = ctx.createLinearGradient(x, y, x + tw, y);
      fallback.addColorStop(0, '#6b21a8');
      fallback.addColorStop(0.55, '#7c3aed');
      fallback.addColorStop(1, '#22d3ee');
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(x + 10, y);
      ctx.lineTo(x + tw, y);
      ctx.lineTo(x + tw - 10, y + th);
      ctx.lineTo(x, y + th);
      ctx.closePath();
      ctx.fillStyle = fallback;
      ctx.fill();
      ctx.restore();
    }
    ctx.save();
    ctx.font = uiCanvasFont(Math.max(9, Math.round(th * 0.42)), '800');
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ffffff';
    ctx.shadowColor = 'rgba(0,0,0,0.95)';
    ctx.shadowBlur = 4;
    ctx.shadowOffsetX = 0;
    ctx.shadowOffsetY = 1;
    var maxTxt = tw * 0.78;
    var draw = lim;
    while (draw.length > 1 && ctx.measureText(draw).width > maxTxt) {
      draw = draw.slice(0, -1);
    }
    ctx.fillText(draw, x + tw / 2, y + th / 2 + 0.5);
    ctx.restore();
    return { w: tw, h: th };
  }

  function drawShareStatCard(ctx, x, y, w, h, card, imgs, complete, perfect) {
    var padX = 10;
    var tone = card.tone || 'neutral';
    var numColor =
      tone === 'accent'
        ? '#00d4ff'
        : tone === 'gold'
          ? '#ffd700'
          : tone === 'orange'
            ? '#ff9500'
            : tone === 'role-1'
              ? '#f87171'
              : tone === 'role-3'
                ? '#fde047'
                : tone === 'role-2'
                  ? '#93c5fd'
                  : tone === 'skill-hp'
                    ? '#6ee7b7'
                    : tone === 'skill-en'
                      ? '#fde047'
                      : tone === 'skill-hybrid'
                        ? '#d8b4fe'
                        : '#f0f2f7';
    var border =
      perfect
        ? 'rgba(255,215,0,0.5)'
        : complete
          ? 'rgba(255,215,0,0.28)'
          : 'rgba(30,41,59,0.95)';

    drawRoundRect(ctx, x, y, w, h, 10);
    ctx.fillStyle = '#141c2b';
    ctx.fill();
    /* 1.5 cyan edge on stat cards */
    ctx.strokeStyle = perfect
      ? 'rgba(255,215,0,0.5)'
      : complete
        ? 'rgba(255,215,0,0.28)'
        : 'rgba(0,217,255,0.45)';
    ctx.lineWidth = 1;
    ctx.stroke();
    art15ChamferPath(ctx, x + 1, y + 1, w - 2, h - 2);
    ctx.strokeStyle = perfect ? 'rgba(255,215,0,0.25)' : 'rgba(0,217,255,0.2)';
    ctx.stroke();

    if (card.splitRight) {
      var halfW = w / 2;
      drawShareStatHalf(
        ctx,
        x,
        y,
        halfW,
        h,
        {
          label: card.label,
          n: card.n,
          d: card.d,
          pct: card.pct,
          lead: card.lead
        },
        imgs,
        numColor,
        tone
      );
      ctx.beginPath();
      ctx.moveTo(x + halfW, y + 10);
      ctx.lineTo(x + halfW, y + h - 10);
      ctx.strokeStyle = 'rgba(132,148,174,0.28)';
      ctx.lineWidth = 1;
      ctx.stroke();
      drawShareStatHalf(ctx, x + halfW, y, halfW, h, card.splitRight, imgs, numColor, tone);
      return;
    }

    var leadX = x + padX;
    var leadY = y + 12;
    var labelX = leadX;
    var headerBottom = leadY + 16;
    if (card.lead === 'owned' && imgs.owned) {
      ctx.drawImage(imgs.owned, leadX, leadY - 1, 18, 18);
      labelX = leadX + 22;
      headerBottom = Math.max(headerBottom, leadY + 17);
    } else if (card.lead === 'max_lb' && imgs.maxLb) {
      var si;
      for (si = 0; si < 3; si++) {
        ctx.drawImage(imgs.maxLb, leadX + si * 15, leadY, 15, 15);
      }
      labelX = leadX + 3 * 15 + 5;
      headerBottom = Math.max(headerBottom, leadY + 15);
    } else if (card.lead === 'limited') {
      /* Chip sized to leave room for POSSESSED + counts under it */
      var limBadge = drawShareLimitedBadge(
        ctx,
        leadX,
        leadY - 1,
        imgs && imgs.limLabel,
        limitedWord(),
        Math.min(86, Math.max(64, w * 0.38))
      );
      labelX = leadX + limBadge.w + 6;
      headerBottom = Math.max(headerBottom, leadY - 1 + limBadge.h);
    } else if (card.lead === 'role') {
      var roleImg =
        card.roleId === '1'
          ? imgs.role1
          : card.roleId === '3'
            ? imgs.role3
            : imgs.role2;
      if (roleImg) {
        ctx.drawImage(roleImg, leadX, leadY - 1, 17, 17);
        labelX = leadX + 22;
        headerBottom = Math.max(headerBottom, leadY + 16);
      }
    } else if (card.lead === 'skill') {
      var skillImg =
        card.roleId === 'hp'
          ? imgs.skillHp
          : card.roleId === 'en'
            ? imgs.skillEn
            : imgs.skillHybrid;
      if (skillImg) {
        ctx.drawImage(skillImg, leadX, leadY - 1, 17, 17);
        labelX = leadX + 22;
        headerBottom = Math.max(headerBottom, leadY + 16);
      }
    }

    ctx.fillStyle = '#8494ae';
    ctx.font = uiCanvasFont(13, '600');
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    var labelMax = w - (labelX - x) - padX;
    var label = String(card.label || '');
    if (!isCjkUiLang()) label = label.toUpperCase();
    label = shareFitText(ctx, label, labelMax);
    var labelLineH = shareTextLineH(13);
    /* Vertically center POSSESSED with the Limited chip when present */
    var labelY =
      card.lead === 'limited'
        ? leadY - 1 + Math.max(0, (headerBottom - (leadY - 1) - labelLineH) / 2)
        : leadY + 1;
    ctx.fillText(label, labelX, labelY);
    headerBottom = Math.max(headerBottom, labelY + labelLineH);

    var numY = Math.max(y + 38, headerBottom + 4);
    /* Keep bar clear — nudge numbers up if card is tight */
    var barTop = y + h - 22;
    var numBlockH = card.maxed != null ? shareTextLineH(24) + shareTextLineH(11) + 4 : shareTextLineH(24);
    if (numY + numBlockH > barTop) numY = Math.max(headerBottom + 2, barTop - numBlockH);

    var nStr = String(card.n);
    var dStr = ' / ' + card.d;
    ctx.font = uiCanvasFont(24, '600');
    ctx.fillStyle = numColor;
    ctx.fillText(nStr, x + padX, numY);
    var nW = ctx.measureText(nStr).width;
    ctx.font = uiCanvasFont(16, '600');
    ctx.fillStyle = '#8494ae';
    ctx.fillText(dStr, x + padX + nW, numY + 6);
    if (card.maxed != null) {
      var maxNote = t('max_lb') + ' ' + (card.maxed | 0);
      ctx.font = uiCanvasFont(11, '600');
      ctx.fillStyle = 'rgba(132,148,174,0.95)';
      ctx.fillText(
        shareFitText(ctx, maxNote, w - padX * 2),
        x + padX,
        numY + shareTextLineH(24)
      );
    }

    drawShareStatBar(ctx, x + padX, y + h - 18, w - padX * 2, 8, card.pct, tone);
  }

  /* Shared export frame — unit + supporter open side-by-side at the same chrome scale */
  var SHARE_REPORT_TARGET_W = 1160;
  /* ~supporter aspect (2320×3492 @2×). Header/icons stay absolute; body densifies to fit. */
  var SHARE_REPORT_TARGET_H = Math.round(SHARE_REPORT_TARGET_W * (3492 / 2320));

  function fitShareReportGrid(n, gridW, bodyBudget) {
    n = Math.max(1, n | 0);
    bodyBudget = Math.max(160, bodyBudget | 0);
    var best = null;
    var cols;
    for (cols = 5; cols <= 10; cols++) {
      var gapX = cols >= 8 ? 8 : 10;
      var cellW = Math.floor((gridW - (cols - 1) * gapX) / cols);
      if (cellW < 84) continue;
      var cellH = Math.round((cellW * 504) / 900);
      var rowsN = Math.ceil(n / cols);
      var gapY = 8;
      var gridH = rowsN * cellH + Math.max(0, rowsN - 1) * gapY;
      if (gridH > bodyBudget) {
        var minGap = 4;
        var maxCellH = rowsN > 1
          ? Math.floor((bodyBudget - (rowsN - 1) * minGap) / rowsN)
          : bodyBudget;
        if (maxCellH < 36) continue;
        cellH = Math.min(cellH, maxCellH);
        cellW = Math.min(cellW, Math.round((cellH * 900) / 504));
        gapY = minGap;
        gridH = rowsN * cellH + Math.max(0, rowsN - 1) * gapY;
        if (gridH > bodyBudget) continue;
      } else {
        /* Spread leftover vertical space a bit, but keep cells from looking sparse */
        if (rowsN > 1) {
          var room = bodyBudget - rowsN * cellH;
          gapY = Math.min(24, Math.max(6, Math.floor(room / (rowsN - 1))));
          gridH = rowsN * cellH + (rowsN - 1) * gapY;
        }
      }
      var usedW = cols * cellW + (cols - 1) * gapX;
      var score = cellW * 1000 - cols;
      if (!best || score > best.score) {
        best = {
          cols: cols,
          gapX: gapX,
          gapY: gapY,
          cellW: cellW,
          cellH: cellH,
          rowsN: rowsN,
          gridH: gridH,
          usedW: usedW,
          score: score
        };
      }
    }
    if (best) return best;
    /* Last resort — tiny cells, still honor width */
    cols = 10;
    var gapX2 = 6;
    var cw = Math.max(64, Math.floor((gridW - (cols - 1) * gapX2) / cols));
    var ch = Math.max(36, Math.round((cw * 504) / 900));
    var rn = Math.ceil(n / cols);
    return {
      cols: cols,
      gapX: gapX2,
      gapY: 4,
      cellW: cw,
      cellH: ch,
      rowsN: rn,
      gridH: rn * ch + Math.max(0, rn - 1) * 4,
      usedW: cols * cw + (cols - 1) * gapX2,
      score: 0
    };
  }

  /* Locale “THE JOURNEY” plates for units 1.5 Save (EN / JA / TW·HK) */
  var SHARE_JOURNEY = {
    EN: '/static/images/UI/f655e384e9c3.webp',
    JA: '/static/images/UI/80633a606adb.webp',
    TW: '/static/images/UI/9b63143f41a6.webp',
    HK: '/static/images/UI/9b63143f41a6.webp'
  };

  function shareJourneyArtPath() {
    return SHARE_JOURNEY[normLang(state.lang)] || SHARE_JOURNEY.EN;
  }

  function prefetchJourneyArts() {
    var keys = Object.keys(SHARE_JOURNEY);
    for (var i = 0; i < keys.length; i++) {
      try {
        loadImage(imgUrl(SHARE_JOURNEY[keys[i]]));
      } catch (_) {}
    }
  }

  function drawShareJourneyBanner(ctx, img, W, bandTop, bandH, opts) {
    if (!img || !bandH) return;
    var iw = img.naturalWidth || img.width || 0;
    var ih = img.naturalHeight || img.height || 0;
    if (!iw || !ih) return;
    opts = opts || {};
    var boxX = opts.boxX != null ? opts.boxX : 0;
    var boxW = opts.boxW != null ? opts.boxW : W;
    if (boxW < 8) return;
    var maxW = Math.min(boxW * (opts.wFrac != null ? opts.wFrac : 0.78), opts.maxW || 860);
    var maxH = Math.min(
      Math.max(bandH * (opts.hFrac != null ? opts.hFrac : 0.9), opts.minH || 200),
      opts.maxH || 320
    );
    var s = Math.min(maxW / iw, maxH / ih);
    var dw = Math.max(1, Math.round(iw * s));
    var dh = Math.max(1, Math.round(ih * s));
    var x = Math.round(boxX + (boxW - dw) / 2);
    var y = Math.round(bandTop + Math.max(0, (bandH - dh) / 2));
    ctx.save();
    ctx.globalAlpha = opts.alpha != null ? opts.alpha : 0.96;
    ctx.drawImage(img, x, y, dw, dh);
    ctx.restore();
  }

  async function generateShareImage() {
    var rows = activeList();
    var st = computeStats(statsRows());
    var complete = st.total > 0 && st.owned >= st.total;
    var perfect = complete && st.maxed >= (st.lbEligible || 0);
    var ultShareEarly = shareUltChipOpts(null);
    var pad = 44;
    var W = SHARE_REPORT_TARGET_W;
    var H = SHARE_REPORT_TARGET_H;
    var gridW = W - pad * 2;
    var footReserve = pad + 48;
    var playerName = currentUsername();
    /* Ring top-aligned with header pad (cuts empty air above). */
    var emblemSize = Math.round(Math.min(236, Math.max(196, W * 0.32)));
    var emblemTop = pad;
    var pctStr = pctDisplayKey(st.pct);
    var logoSizeHint = 64;
    var textXHint = pad + logoSizeHint + 16;
    var maxTitleW = Math.max(160, W - textXHint - pad - emblemSize - 28);
    var maxPctW = Math.max(160, W - pad * 2 - emblemSize - 36);

    try {
      await ensureTekoForCanvas();
      if (document.fonts && document.fonts.load) {
        await Promise.all([
          document.fonts.load('700 58px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('700 42px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('700 20px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('600 32px "' + GGEN_TEKO_FAM + '"')
        ]);
        if (isCjkUiLang()) {
          try {
            await Promise.all([
              document.fonts.load('bold 14px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 16px "UDShinGoStdTCMed"'),
              document.fonts.load('bold 26px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 42px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 58px "ShinGoPr6DeBold"')
            ]);
          } catch (_) {}
        }
      }
    } catch (_) {}

    /* Compact possession head — sized vs donut so % reads at similar visual weight */
    var sharePctNumSize = Math.round(Math.min(64, Math.max(54, emblemSize * 0.28)));
    var mctx = document.createElement('canvas').getContext('2d');
    var titleMeas = measureShareReportTitleBlock(mctx, maxTitleW, playerName);
    var titleBottom = pad + titleMeas.h;
    var pctBox = measureSharePossessionHead(
      mctx,
      pctStr,
      complete,
      perfect,
      sharePctNumSize,
      maxPctW,
      ultShareEarly
    );
    var pctPanelY = titleBottom + 6;
    var legendRowH = Math.max(18, shareTextLineH(13) + 2);
    var legendBlockH = 3 * legendRowH + 12;
    var gaugeRowBottom = Math.max(
      pctPanelY + pctBox.h,
      emblemTop + emblemSize + legendBlockH
    );
    var subY = gaugeRowBottom + 16;
    var cardColsLayout = 3;
    var cardRowsLayout = 2;
    var cardGapLayout = 10;
    /* Slightly taller cards for CJK so label / counts / bar do not collide */
    var cardHLayout = isCjkUiLang() ? 108 : 96;
    var subBlockH =
      cardRowsLayout * cardHLayout + (cardRowsLayout - 1) * cardGapLayout;
    var headerH = subY + subBlockH + 20;
    var bodyBudget = Math.max(200, H - headerH - footReserve);
    var gridLayout = fitShareReportGrid(rows.length || 1, gridW, bodyBudget);
    var cols = gridLayout.cols;
    var gapX = gridLayout.gapX;
    var gapY = gridLayout.gapY;
    var cellW = gridLayout.cellW;
    var cellH = gridLayout.cellH;
    var gridH = gridLayout.gridH;
    var gridOriginX = pad + Math.floor((gridW - gridLayout.usedW) / 2);
    /* 2× layout — crisp enough; 3× + full-art was the main save lag */
    var scale = 2;
    var canvas = document.createElement('canvas');
    canvas.width = W * scale;
    canvas.height = H * scale;
    var ctx = canvas.getContext('2d');
    if (ctx.imageSmoothingEnabled != null) ctx.imageSmoothingEnabled = true;
    try {
      ctx.imageSmoothingQuality = 'high';
    } catch (_) {}
    ctx.scale(scale, scale);

    var bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, perfect ? '#221808' : complete ? '#1a1610' : '#111827');
    bg.addColorStop(0.4, '#111827');
    bg.addColorStop(1, '#0a0e17');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
    if (complete) {
      var glowCx = W - pad - emblemSize / 2;
      var glowCy = emblemTop + emblemSize / 2;
      var glow = ctx.createRadialGradient(glowCx, glowCy, 8, glowCx, glowCy, perfect ? 300 : 240);
      glow.addColorStop(0, perfect ? 'rgba(255,215,0,0.22)' : 'rgba(255,215,0,0.14)');
      glow.addColorStop(0.45, perfect ? 'rgba(255,180,40,0.1)' : 'rgba(0,212,255,0.06)');
      glow.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, W, headerH + 40);
    }
    if (perfect) {
      var edge = ctx.createLinearGradient(0, 0, W, 0);
      edge.addColorStop(0, 'rgba(255,215,0,0.55)');
      edge.addColorStop(0.5, 'rgba(0,212,255,0.45)');
      edge.addColorStop(1, 'rgba(255,215,0,0.55)');
      ctx.strokeStyle = edge;
      ctx.lineWidth = 3;
      ctx.strokeRect(1.5, 1.5, W - 3, H - 3);
      ctx.strokeStyle = 'rgba(255,215,0,0.25)';
      ctx.lineWidth = 1;
      ctx.strokeRect(6.5, 6.5, W - 13, H - 13);
    } else {
      ctx.strokeStyle = complete ? 'rgba(255,215,0,0.45)' : '#1e293b';
      ctx.lineWidth = 1;
      ctx.strokeRect(0.5, 0.5, W - 1, H - 1);
    }

    var scenePick = pickShareSceneBg();
    var typeIconPath =
      state.type === 'supporters' ? TYPE_ICON_SUPP_FILL : TYPE_ICON_UNIT_FILL;
    var suppFr = SUPPORTER_TB_FRAME_MAP.UR;
    var isSupp = state.type === 'supporters';

    var packed = await Promise.all([
      loadImage(imgUrl(scenePick)),
      loadImage(imgUrl('/static/images/UI/IMG_Common_Logo_ETERNALBASE.webp')),
      loadImage(imgUrl(typeIconPath)),
      loadImage(imgUrl(STAT_ICON_OWNED)),
      loadImage(imgUrl(STAT_ICON_LB_MAX)),
      loadImage(imgUrl(ROLE_ICON['1'])),
      loadImage(imgUrl(ROLE_ICON['3'])),
      loadImage(imgUrl(ROLE_ICON['2'])),
      loadImage(imgUrl(SKILL_ICON_HP)),
      loadImage(imgUrl(SKILL_ICON_EN)),
      loadImage(imgUrl(SKILL_ICON_HYBRID)),
      loadImage(imgUrl(LB_ICONS.None)),
      loadImage(imgUrl(LB_ICONS.Neutral)),
      loadImage(imgUrl(LB_ICONS.Max)),
      loadImage(imgUrl(RARITY_BASE_MAP.UR)),
      loadImage(imgUrl(RARITY_FRAME_MAP.UR)),
      loadImage(imgUrl(TB_SUPPORTER_TB_BASE)),
      loadImage(imgUrl(suppFr.lr)),
      loadImage(imgUrl(suppFr.tb)),
      loadImage(imgUrl('/static/images/UI/UI_Common_MenuIcon_Language.webp')),
      loadImage(imgUrl(LIMITED_UR_LABEL_BASE)),
      loadImage(imgUrl(ULT_ICON)),
      Promise.all(
        rows.map(function (row) {
          var media = rowDisplayMedia(row);
          return loadImage(imgUrl(media.art || media.thum || ''));
        })
      )
    ]);
    var sceneArt = packed[0];
    var logo = packed[1];
    var typeIconImg = packed[2];
    var shareStatImgs = {
      owned: packed[3],
      maxLb: packed[4],
      role1: packed[5],
      role3: packed[6],
      role2: packed[7],
      skillHp: packed[8],
      skillEn: packed[9],
      skillHybrid: packed[10],
      lbNeutral: packed[12],
      limLabel: packed[20]
    };
    var iconNone = packed[11];
    var iconNeutral = packed[12];
    var iconMax = packed[13];
    var unitBaseImg = packed[14];
    var unitFrameImg = packed[15];
    var suppBaseImg = packed[16];
    var suppLrImg = packed[17];
    var suppTbImg = packed[18];
    var langIcon = packed[19];
    var limLabelImg = packed[20];
    var ultIconImg = packed[21];
    var thumbs = packed[22];
    var ultShareOpts = shareUltChipOpts(ultIconImg);

    var headerArtH = Math.max(120, subY - 6);
    drawShareHeaderSceneArt(ctx, sceneArt, W, headerArtH);

    var logoSize = 64;
    var textX = pad + (logo ? logoSize + 16 : 0);
    if (logo) {
      ctx.drawImage(logo, pad, pad, logoSize, logoSize);
    }
    var titleMaxW = Math.max(160, W - textX - pad - emblemSize - 28);
    drawShareReportTitleBlock(ctx, textX, pad, titleMaxW, playerName, titleMeas);

    drawSharePossessionHead(
      ctx,
      pad,
      pctPanelY,
      pctStr,
      complete,
      perfect,
      sharePctNumSize,
      maxPctW,
      ultShareOpts
    );

    var shareBuckets = donutBucketsFromStats(st);
    drawRoundedRoleDonut(
      ctx,
      W - pad - emblemSize / 2,
      emblemTop + emblemSize / 2,
      emblemSize,
      shareBuckets,
      {
        complete: complete,
        perfect: perfect,
        iconImg: typeIconImg,
        stroke: Math.max(8, emblemSize * 0.08),
        gap: 0.16
      }
    );
    var legendX = W - pad - emblemSize;
    var legendY = emblemTop + emblemSize + 10;
    drawShareDonutLegend(ctx, legendX, legendY, shareBuckets);

    var shareStatCards = [
      {
        label: t('owned'),
        n: st.owned,
        d: st.total,
        pct: statBarPct(st.owned, st.total),
        tone: 'accent',
        lead: 'owned'
      },
      {
        label: t('max_lb'),
        n: st.maxed,
        d: st.total,
        pct: statBarPct(st.maxed, st.total),
        tone: 'gold',
        lead: 'max_lb',
        splitRight: {
          label: t('lb_progress'),
          n: st.lbTotal,
          d: st.lbMax,
          pct: statBarPct(st.lbTotal, st.lbMax),
          lead: 'lb_progress'
        }
      },
      {
        label: t('owned'),
        n: st.limOwned,
        d: st.limTotal,
        pct: statBarPct(st.limOwned, st.limTotal),
        tone: 'orange',
        lead: 'limited'
      }
    ];
    if (state.type !== 'supporters') {
      ['1', '3', '2'].forEach(function (rid) {
        var b = st.byRole[rid];
        shareStatCards.push({
          label: t('role_owned', { role: roleLabel(rid) }),
          n: b.o,
          d: b.t,
          pct: statBarPct(b.o, b.t),
          tone: 'role-' + rid,
          lead: 'role',
          roleId: rid,
          maxed: b.m || 0
        });
      });
    } else {
      [
        { id: 'hp', key: 'skill_hp' },
        { id: 'en', key: 'skill_en' },
        { id: 'hybrid', key: 'skill_hybrid' }
      ].forEach(function (sk) {
        var b = st.bySkill[sk.id] || { t: 0, o: 0, m: 0 };
        shareStatCards.push({
          label: t(sk.key),
          n: b.o,
          d: b.t,
          pct: statBarPct(b.o, b.t),
          tone: 'skill-' + sk.id,
          lead: 'skill',
          roleId: sk.id,
          maxed: b.m || 0
        });
      });
    }

    var cardCols = 3;
    var cardRows = Math.ceil(shareStatCards.length / cardCols);
    var cardGap = 10;
    var cardW = (gridW - cardGap * (cardCols - 1)) / cardCols;
    var cardH = cardHLayout;
    for (var sci = 0; sci < shareStatCards.length; sci++) {
      var sc = shareStatCards[sci];
      var scCol = sci % cardCols;
      var scRow = Math.floor(sci / cardCols);
      var scx = pad + scCol * (cardW + cardGap);
      var scy = subY + scRow * (cardH + cardGap);
      drawShareStatCard(ctx, scx, scy, cardW, cardH, sc, shareStatImgs, complete, perfect);
    }

    /* 1.5 page cells: hex glow bg + cover art + chamfer brackets */
    var UNOWNED_ALPHA = 0.28;
    var UNOWNED_VEIL = 'rgba(2,6,14,0.55)';
    var gridY = headerH;
    var drawBatch = 20;
    var cellBgTile = buildArt15CellBg(cellW, cellH);

    function drawCoverArt15(c, img, dx, dy, dw, dh) {
      if (!img) return;
      var iw = img.naturalWidth || img.width || 0;
      var ih = img.naturalHeight || img.height || 0;
      if (!iw || !ih) return;
      var sc = Math.max(dw / iw, dh / ih);
      var sw = dw / sc;
      var sh = dh / sc;
      var sx = (iw - sw) / 2;
      var sy = Math.max(0, (ih - sh) * 0.28);
      c.drawImage(img, sx, sy, sw, sh, dx, dy, dw, dh);
    }

    for (var i = 0; i < rows.length; i++) {
      if (i > 0 && i % drawBatch === 0) {
        await new Promise(function (r) {
          if (typeof requestAnimationFrame === 'function') requestAnimationFrame(function () {
            r();
          });
          else setTimeout(r, 0);
        });
      }
      var row = rows[i];
      var col = i % cols;
      var rowIdx = Math.floor(i / cols);
      var x = gridOriginX + col * (cellW + gapX);
      var y = gridY + rowIdx * (cellH + gapY);
      var st = rowState(row);
      var lb = st.lb;
      var im = thumbs[i];
      var owned = st.owned;
      var accent = !owned ? 'rgba(90,110,140,0.55)' : (!st.skipLb && lb >= 3) ? '#ffd700' : '#00d9ff';

      ctx.save();
      if (!owned) {
        ctx.filter = 'grayscale(0.65) brightness(0.44)';
        ctx.globalAlpha = UNOWNED_ALPHA;
      }

      ctx.save();
      art15ChamferPath(ctx, x, y, cellW, cellH);
      ctx.clip();
      /* Quiet 1.5 plate under art — never compete with the unit */
      ctx.drawImage(cellBgTile, x, y, cellW, cellH);
      if (im) {
        drawCoverArt15(ctx, im, x, y, cellW, cellH);
        if (owned) {
          /* Owned only: whisper of hex through the portrait */
          ctx.save();
          ctx.globalCompositeOperation = 'source-atop';
          ctx.globalAlpha = 0.1;
          ctx.drawImage(cellBgTile, x, y, cellW, cellH);
          ctx.restore();
        } else {
          /* Unowned: heavy dark veil so owned cells pop */
          ctx.fillStyle = UNOWNED_VEIL;
          ctx.fillRect(x, y, cellW, cellH);
        }
      } else if (!owned) {
        ctx.fillStyle = UNOWNED_VEIL;
        ctx.fillRect(x, y, cellW, cellH);
      }
      ctx.restore();

      ctx.filter = 'none';
      ctx.globalAlpha = 1;
      art15ChamferPath(ctx, x + 0.5, y + 0.5, cellW - 1, cellH - 1);
      ctx.strokeStyle = accent;
      ctx.lineWidth = lb >= 3 ? 2.5 : 1.75;
      ctx.stroke();

      var bw = cellW * 0.18;
      var bh = cellH * 0.2;
      ctx.strokeStyle = accent;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x + 2, y + bh);
      ctx.lineTo(x + 2, y + cellH * 0.12 + 2);
      ctx.lineTo(x + bw, y + 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x + cellW - bw, y + 2);
      ctx.lineTo(x + cellW - 2, y + 2);
      ctx.lineTo(x + cellW - 2, y + bh);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x + 2, y + cellH - bh);
      ctx.lineTo(x + 2, y + cellH - 2);
      ctx.lineTo(x + bw, y + cellH - 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x + cellW - bw, y + cellH - 2);
      ctx.lineTo(x + cellW - 2, y + cellH - cellH * 0.12 - 2);
      ctx.lineTo(x + cellW - 2, y + cellH - bh);
      ctx.stroke();
      ctx.restore();

      if (row.is_limited_time) {
        var limLabel = isCjkUiLang() ? limitedWord() : limitedWord().toUpperCase();
        var limW = Math.min(cellW * 0.72, 118);
        var limH = limW * (88 / 282);
        var limX = x + (cellW - limW) / 2;
        var limY = y + 5;
        ctx.save();
        if (!owned) ctx.globalAlpha = UNOWNED_ALPHA;
        if (limLabelImg) {
          ctx.drawImage(limLabelImg, limX, limY, limW, limH);
        } else {
          drawRoundRect(ctx, limX, limY, limW, limH, 3);
          ctx.fillStyle = '#5b21b6';
          ctx.fill();
        }
        ctx.fillStyle = '#fff';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.font = uiCanvasFont(Math.max(9, Math.round(limH * 0.42)), '700');
        ctx.shadowColor = 'rgba(0,0,0,0.95)';
        ctx.shadowBlur = 6;
        ctx.shadowOffsetX = 0;
        ctx.shadowOffsetY = 2;
        ctx.fillText(limLabel, limX + limW / 2, limY + limH / 2 + 0.5);
        ctx.shadowBlur = 0;
        ctx.shadowOffsetY = 0;
        ctx.restore();
      }

      if (lb >= 1) {
        var slots =
          lb === 1
            ? [iconNeutral, iconNone, iconNone]
            : lb === 2
              ? [iconNeutral, iconNeutral, iconNone]
              : [iconMax, iconMax, iconMax];
        var iw = 20;
        var gapI = 3;
        var totalW = slots.length * iw + (slots.length - 1) * gapI;
        var sx0 = x + (cellW - totalW) / 2;
        var sy = y + cellH - Math.round(iw * 0.4);
        ctx.save();
        if (!owned) ctx.globalAlpha = UNOWNED_ALPHA;
        for (var si = 0; si < slots.length; si++) {
          if (slots[si]) ctx.drawImage(slots[si], sx0 + si * (iw + gapI), sy, iw, iw);
        }
        ctx.restore();
      }
    }

    var footY = H - footReserve + 22;
    ctx.strokeStyle = '#1e293b';
    ctx.beginPath();
    ctx.moveTo(pad, footY);
    ctx.lineTo(W - pad, footY);
    ctx.stroke();
    ctx.fillStyle = '#00d4ff';
    ctx.font = uiCanvasFont(14, 'bold');
    var foot = siteUrl().replace(/^https?:\/\//, '');
    var footIcon = 16;
    var footGap = 6;
    var footTextX = pad;
    if (langIcon) {
      ctx.drawImage(langIcon, pad, footY + 12, footIcon, footIcon);
      footTextX = pad + footIcon + footGap;
    }
    ctx.fillText(foot, footTextX, footY + 14);

    return canvas;
  }

  var SHARE15_BG = '/static/images/Background/ba12d723fcaa.webp';
  var SHARE15_BADGE = '/static/images/UI/4edfa4b3577f.webp';

  function drawShare15UnitBackdrop(ctx, img, x, y, w, h) {
    if (!img || !w || !h) {
      ctx.fillStyle = '#050810';
      ctx.fillRect(x, y, w, h);
      return;
    }
    var iw = img.naturalWidth || img.width || 0;
    var ih = img.naturalHeight || img.height || 0;
    if (!iw || !ih) {
      ctx.fillStyle = '#050810';
      ctx.fillRect(x, y, w, h);
      return;
    }
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y, w, h);
    ctx.clip();
    /*
      Original plate is only 831×720 — stretched cover looks muddy when zoomed.
      Prefer sharp native-size tiles (or the baked hi plate) over heavy upscale.
    */
    var tw = iw;
    var th = ih;
    if (tw >= w && th >= h) {
      var s = Math.max(w / tw, h / th);
      var dw = tw * s;
      var dh = th * s;
      if (ctx.imageSmoothingEnabled != null) ctx.imageSmoothingEnabled = true;
      try {
        ctx.imageSmoothingQuality = 'high';
      } catch (_) {}
      ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
    } else {
      if (ctx.imageSmoothingEnabled != null) ctx.imageSmoothingEnabled = false;
      var row = 0;
      for (var ty = y - th; ty < y + h; ty += th, row++) {
        var xOff = row % 2 ? -(tw >> 1) : 0;
        for (var tx = x + xOff - tw; tx < x + w; tx += tw) {
          ctx.drawImage(img, tx, ty, tw, th);
        }
      }
      if (ctx.imageSmoothingEnabled != null) ctx.imageSmoothingEnabled = true;
    }
    ctx.fillStyle = 'rgba(0,0,0,0.16)';
    ctx.fillRect(x, y, w, h);
    ctx.restore();
  }

  function pyramidRowsForCount(n) {
    /* Wider base within the shared report frame (was 8; avoid old 12-wide sprawl). */
    n = Math.max(0, n | 0);
    if (!n) return [];
    var MAX_COLS = 10;
    var rows = [];
    var left = n;
    var w = Math.max(2, Math.min(4, Math.ceil(Math.sqrt(n / 2)) - 1));
    while (left > 0) {
      var take = Math.min(w, MAX_COLS, left);
      rows.push(take);
      left -= take;
      w = Math.min(MAX_COLS, w + 1);
    }
    /* Absorb tiny last rows so the base doesn't look broken */
    while (rows.length >= 2 && rows[rows.length - 1] < 4) {
      if (rows[rows.length - 2] < MAX_COLS) {
        var stub = rows.pop();
        rows[rows.length - 1] += stub;
        if (rows[rows.length - 1] > MAX_COLS) {
          var over = rows[rows.length - 1] - MAX_COLS;
          rows[rows.length - 1] = MAX_COLS;
          rows.push(over);
          break;
        }
        continue;
      }
      var moved = false;
      var i;
      for (i = rows.length - 2; i >= 0; i--) {
        var floor = i === 0 ? 2 : rows[i - 1];
        if (rows[i] > floor && rows[i] > 2) {
          rows[i]--;
          rows[rows.length - 1]++;
          moved = true;
          if (rows[rows.length - 1] >= 4) break;
        }
      }
      if (!moved) break;
    }
    return rows;
  }

  function fitContain(sw, sh, mw, mh) {
    var s = Math.min(mw / sw, mh / sh, 1);
    return { w: Math.max(1, Math.round(sw * s)), h: Math.max(1, Math.round(sh * s)) };
  }

  function silhouetteUnit(src, dw, dh) {
    var c = document.createElement('canvas');
    c.width = dw;
    c.height = dh;
    var g = c.getContext('2d');
    g.drawImage(src, 0, 0, dw, dh);
    var id = g.getImageData(0, 0, dw, dh);
    var d = id.data;
    for (var i = 0; i < d.length; i += 4) {
      if (d[i + 3] > 40) {
        d[i] = 6;
        d[i + 1] = 8;
        d[i + 2] = 12;
        d[i + 3] = 245;
      } else {
        d[i + 3] = 0;
      }
    }
    g.putImageData(id, 0, 0);
    return c;
  }

  function drawLbPipsTight(ctx, icons, lb, cx, footY, pipH) {
    if (lb < 0) return;
    var keys =
      lb === 0
        ? [icons.none, icons.none, icons.none]
        : lb === 1
          ? [icons.neutral, icons.none, icons.none]
          : lb === 2
            ? [icons.neutral, icons.neutral, icons.none]
            : [icons.max, icons.max, icons.max];
    var gap = 1;
    var total = 0;
    var sizes = [];
    var i;
    for (i = 0; i < keys.length; i++) {
      var im = keys[i];
      if (!im) {
        sizes.push({ w: pipH, h: pipH, im: null });
        total += pipH + (i ? gap : 0);
        continue;
      }
      var s = pipH / im.naturalHeight;
      var nw = Math.max(1, Math.round(im.naturalWidth * s));
      sizes.push({ w: nw, h: pipH, im: im });
      total += nw + (i ? gap : 0);
    }
    var x = cx - total / 2;
    for (i = 0; i < sizes.length; i++) {
      var slot = sizes[i];
      if (slot.im) {
        ctx.save();
        ctx.shadowColor = 'rgba(0,0,0,0.75)';
        ctx.shadowBlur = 3;
        ctx.shadowOffsetX = 1;
        ctx.shadowOffsetY = 2;
        ctx.drawImage(slot.im, x, footY, slot.w, slot.h);
        ctx.restore();
      }
      x += slot.w + gap;
    }
  }

  async function generateShareImage15() {
    /* Same report chrome + frame as Regular/supporter — pyramid body densifies to fit. */
    var rows = activeList();
    var st = computeStats(statsRows());
    var complete = st.total > 0 && st.owned >= st.total;
    var perfect = complete && st.maxed >= (st.lbEligible || 0);
    var ultShareEarly15 = shareUltChipOpts(null);
    var n = rows.length;
    var pad = 44;
    var edge = 48;
    var padBot = 56;
    var W = SHARE_REPORT_TARGET_W;
    var H = SHARE_REPORT_TARGET_H;
    var gridW = W - pad * 2;
    var playerName = currentUsername();
    var emblemSize = Math.round(Math.min(236, Math.max(196, W * 0.32)));
    var emblemTop = pad;
    var pctStr = pctDisplayKey(st.pct);
    /* 1.5 anniversary logo can be ~168 wide — reserve that for title measure */
    var textXHint15 = pad + 168 + 16;
    var maxTitleW15 = Math.max(160, W - textXHint15 - pad - emblemSize - 28);
    var maxPctW15 = Math.max(160, W - pad * 2 - emblemSize - 36);

    try {
      await ensureTekoForCanvas();
      if (document.fonts && document.fonts.load) {
        await Promise.all([
          document.fonts.load('700 58px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('700 42px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('700 20px "' + GGEN_TEKO_FAM + '"'),
          document.fonts.load('600 32px "' + GGEN_TEKO_FAM + '"')
        ]);
        if (isCjkUiLang()) {
          try {
            await Promise.all([
              document.fonts.load('bold 14px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 16px "UDShinGoStdTCMed"'),
              document.fonts.load('bold 26px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 42px "ShinGoPr6DeBold"'),
              document.fonts.load('bold 58px "ShinGoPr6DeBold"')
            ]);
          } catch (_) {}
        }
      }
    } catch (_) {}

    var sharePctNumSize = Math.round(Math.min(64, Math.max(54, emblemSize * 0.28)));
    var mctx = document.createElement('canvas').getContext('2d');
    var titleMeas15 = measureShareReportTitleBlock(mctx, maxTitleW15, playerName);
    var titleBottom = pad + titleMeas15.h;
    var pctBox = measureSharePossessionHead(
      mctx,
      pctStr,
      complete,
      perfect,
      sharePctNumSize,
      maxPctW15,
      ultShareEarly15
    );
    var pctPanelY = titleBottom + 6;
    var legendRowH15 = Math.max(18, shareTextLineH(13) + 2);
    var legendBlockH = 3 * legendRowH15 + 12;
    var gaugeRowBottom = Math.max(
      pctPanelY + pctBox.h,
      emblemTop + emblemSize + legendBlockH
    );
    var subY = gaugeRowBottom + 16;
    var cardColsLayout = 3;
    var cardRowsLayout = 2;
    var cardGapLayout = 10;
    var cardHLayout = isCjkUiLang() ? 108 : 96;
    var subBlockH =
      cardRowsLayout * cardHLayout + (cardRowsLayout - 1) * cardGapLayout;
    var headerH = subY + subBlockH + 20;
    var bodyBudget = Math.max(240, H - headerH - edge - padBot);

    var pyramid = pyramidRowsForCount(n);
    var cellW = 188;
    var cellH = 210;
    /* Dense stack like 1.5 anniv SD piles — sit into each other, not side-by-side */
    var overlapX = 0.40;
    var overlapY = 0.32;
    var stepX = Math.round(cellW * (1 - overlapX));
    var stepY = Math.round(cellH * (1 - overlapY));
    var maxCols = 1;
    var ri;
    for (ri = 0; ri < pyramid.length; ri++) maxCols = Math.max(maxCols, pyramid[ri]);
    var contentW = (maxCols - 1) * stepX + cellW;
    var contentH = pyramid.length ? (pyramid.length - 1) * stepY + cellH : cellH;
    var availW = Math.max(320, gridW - edge * 2);
    var fitW = contentW > 0 ? availW / contentW : 1;
    var fitH = contentH > 0 ? bodyBudget / contentH : 1;
    var fit = Math.min(fitW, fitH, 1.08);
    if (contentW > 0 && Math.abs(fit - 1) > 0.01) {
      cellW = Math.max(96, Math.round(cellW * fit));
      cellH = Math.max(108, Math.round(cellH * fit));
      stepX = Math.round(cellW * (1 - overlapX));
      stepY = Math.round(cellH * (1 - overlapY));
      contentW = (maxCols - 1) * stepX + cellW;
      contentH = pyramid.length ? (pyramid.length - 1) * stepY + cellH : cellH;
    }

    /* Same 2× scale as Regular — rim-free draw is already fast */
    var scale = 2;
    var canvas = document.createElement('canvas');
    canvas.width = W * scale;
    canvas.height = H * scale;
    var ctx = canvas.getContext('2d');
    if (ctx.imageSmoothingEnabled != null) ctx.imageSmoothingEnabled = true;
    try {
      ctx.imageSmoothingQuality = 'high';
    } catch (_) {}
    ctx.scale(scale, scale);

    var bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, perfect ? '#221808' : complete ? '#1a1610' : '#111827');
    bg.addColorStop(0.4, '#111827');
    bg.addColorStop(1, '#0a0e17');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
    if (complete) {
      var glowCx = W - pad - emblemSize / 2;
      var glowCy = emblemTop + emblemSize / 2;
      var glow = ctx.createRadialGradient(glowCx, glowCy, 8, glowCx, glowCy, perfect ? 300 : 240);
      glow.addColorStop(0, perfect ? 'rgba(255,215,0,0.22)' : 'rgba(255,215,0,0.14)');
      glow.addColorStop(0.45, perfect ? 'rgba(255,180,40,0.1)' : 'rgba(0,212,255,0.06)');
      glow.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, W, headerH + 40);
    }
    if (perfect) {
      var edgeStroke = ctx.createLinearGradient(0, 0, W, 0);
      edgeStroke.addColorStop(0, 'rgba(255,215,0,0.55)');
      edgeStroke.addColorStop(0.5, 'rgba(0,212,255,0.45)');
      edgeStroke.addColorStop(1, 'rgba(255,215,0,0.55)');
      ctx.strokeStyle = edgeStroke;
      ctx.lineWidth = 3;
      ctx.strokeRect(1.5, 1.5, W - 3, H - 3);
      ctx.strokeStyle = 'rgba(255,215,0,0.25)';
      ctx.lineWidth = 1;
      ctx.strokeRect(6.5, 6.5, W - 13, H - 13);
    } else {
      ctx.strokeStyle = complete ? 'rgba(255,215,0,0.45)' : '#1e293b';
      ctx.lineWidth = 1;
      ctx.strokeRect(0.5, 0.5, W - 1, H - 1);
    }

    var scenePick = pickShareSceneBg();
    var typeIconPath =
      state.type === 'supporters' ? TYPE_ICON_SUPP_FILL : TYPE_ICON_UNIT_FILL;

    var packed = await Promise.all([
      loadImage(imgUrl(scenePick)),
      loadImage(imgUrl(SHARE15_BG)),
      loadImage(imgUrl(SHARE15_BADGE)),
      loadImage(imgUrl(shareJourneyArtPath())),
      loadImage(imgUrl(typeIconPath)),
      loadImage(imgUrl(STAT_ICON_OWNED)),
      loadImage(imgUrl(STAT_ICON_LB_MAX)),
      loadImage(imgUrl(ROLE_ICON['1'])),
      loadImage(imgUrl(ROLE_ICON['3'])),
      loadImage(imgUrl(ROLE_ICON['2'])),
      loadImage(imgUrl(SKILL_ICON_HP)),
      loadImage(imgUrl(SKILL_ICON_EN)),
      loadImage(imgUrl(SKILL_ICON_HYBRID)),
      loadImage(imgUrl(LB_ICONS.None)),
      loadImage(imgUrl(LB_ICONS.Neutral)),
      loadImage(imgUrl(LB_ICONS.Max)),
      loadImage(imgUrl('/static/images/UI/UI_Common_MenuIcon_Language.webp')),
      loadImage(imgUrl(LIMITED_UR_LABEL_BASE)),
      loadImage(imgUrl(ULT_ICON)),
      Promise.all(
        rows.map(function (row) {
          var media = rowDisplayMedia(row);
          return loadImage(imgUrl(media.art || media.thum || ''));
        })
      )
    ]);
    var sceneArt = packed[0];
    var unitBg = packed[1];
    var logo = packed[2];
    var journeyArt = packed[3];
    var typeIconImg = packed[4];
    var shareStatImgs = {
      owned: packed[5],
      maxLb: packed[6],
      role1: packed[7],
      role3: packed[8],
      role2: packed[9],
      skillHp: packed[10],
      skillEn: packed[11],
      skillHybrid: packed[12],
      lbNeutral: packed[14],
      limLabel: packed[17]
    };
    var iconNone = packed[13];
    var iconNeutral = packed[14];
    var iconMax = packed[15];
    var langIcon = packed[16];
    var ultIconImg15 = packed[18];
    var thumbs = packed[19];
    var pipIcons = { none: iconNone, neutral: iconNeutral, max: iconMax };
    var ultShareOpts15 = shareUltChipOpts(ultIconImg15);

    var headerArtH = Math.max(120, subY - 6);
    drawShareHeaderSceneArt(ctx, sceneArt, W, headerArtH);

    var logoSize = 118;
    var textX = pad + (logo ? logoSize + 16 : 0);
    if (logo) {
      var logoH = logoSize;
      var logoW = (logo.naturalWidth * logoH) / Math.max(1, logo.naturalHeight);
      if (logoW > 168) {
        logoW = 168;
        logoH = (logo.naturalHeight * logoW) / Math.max(1, logo.naturalWidth);
      }
      ctx.drawImage(logo, pad, pad - 4, logoW, logoH);
      textX = pad + logoW + 16;
    }
    var titleMaxW15 = Math.max(160, W - textX - pad - emblemSize - 28);
    drawShareReportTitleBlock(ctx, textX, pad, titleMaxW15, playerName, titleMeas15);

    drawSharePossessionHead(
      ctx,
      pad,
      pctPanelY,
      pctStr,
      complete,
      perfect,
      sharePctNumSize,
      maxPctW15,
      ultShareOpts15
    );

    var shareBuckets = donutBucketsFromStats(st);
    drawRoundedRoleDonut(
      ctx,
      W - pad - emblemSize / 2,
      emblemTop + emblemSize / 2,
      emblemSize,
      shareBuckets,
      {
        complete: complete,
        perfect: perfect,
        iconImg: typeIconImg,
        stroke: Math.max(8, emblemSize * 0.08),
        gap: 0.16
      }
    );
    drawShareDonutLegend(
      ctx,
      W - pad - emblemSize,
      emblemTop + emblemSize + 10,
      shareBuckets
    );

    var shareStatCards = [
      {
        label: t('owned'),
        n: st.owned,
        d: st.total,
        pct: statBarPct(st.owned, st.total),
        tone: 'accent',
        lead: 'owned'
      },
      {
        label: t('max_lb'),
        n: st.maxed,
        d: st.total,
        pct: statBarPct(st.maxed, st.total),
        tone: 'gold',
        lead: 'max_lb',
        splitRight: {
          label: t('lb_progress'),
          n: st.lbTotal,
          d: st.lbMax,
          pct: statBarPct(st.lbTotal, st.lbMax),
          lead: 'lb_progress'
        }
      },
      {
        label: t('owned'),
        n: st.limOwned,
        d: st.limTotal,
        pct: statBarPct(st.limOwned, st.limTotal),
        tone: 'orange',
        lead: 'limited'
      }
    ];
    if (state.type !== 'supporters') {
      ['1', '3', '2'].forEach(function (rid) {
        var b = st.byRole[rid];
        shareStatCards.push({
          label: t('role_owned', { role: roleLabel(rid) }),
          n: b.o,
          d: b.t,
          pct: statBarPct(b.o, b.t),
          tone: 'role-' + rid,
          lead: 'role',
          roleId: rid,
          maxed: b.m || 0
        });
      });
    } else {
      [
        { id: 'hp', key: 'skill_hp' },
        { id: 'en', key: 'skill_en' },
        { id: 'hybrid', key: 'skill_hybrid' }
      ].forEach(function (sk) {
        var b = st.bySkill[sk.id] || { t: 0, o: 0, m: 0 };
        shareStatCards.push({
          label: t(sk.key),
          n: b.o,
          d: b.t,
          pct: statBarPct(b.o, b.t),
          tone: 'skill-' + sk.id,
          lead: 'skill',
          roleId: sk.id,
          maxed: b.m || 0
        });
      });
    }

    var cardCols = 3;
    var cardGap = 10;
    var cardW = (gridW - cardGap * (cardCols - 1)) / cardCols;
    var cardH = cardHLayout;
    for (var sci = 0; sci < shareStatCards.length; sci++) {
      var sc = shareStatCards[sci];
      var scCol = sci % cardCols;
      var scRow = Math.floor(sci / cardCols);
      var scx = pad + scCol * (cardW + cardGap);
      var scy = subY + scRow * (cardH + cardGap);
      drawShareStatCard(ctx, scx, scy, cardW, cardH, sc, shareStatImgs, complete, perfect);
    }

    /* Anniversary starfield behind the pyramid units only */
    drawShare15UnitBackdrop(ctx, unitBg, 0, headerH, W, H - headerH);

    var slots = [];
    var cursor = 0;
    var y = headerH + edge / 2;
    var originX = pad + (gridW - contentW) / 2;
    for (ri = 0; ri < pyramid.length; ri++) {
      var count = pyramid[ri];
      var rowSpan = (count - 1) * stepX + cellW;
      var xStart = originX + (contentW - rowSpan) / 2;
      var rowScale = 0.86 + (0.14 * ri) / Math.max(1, pyramid.length - 1);
      var mw = Math.round(cellW * rowScale);
      var mh = Math.round(cellH * rowScale);
      for (var j = 0; j < count; j++) {
        var row = rows[cursor];
        var thumb = thumbs[cursor];
        var st = row ? rowState(row) : { owned: false, lb: -1, skipLb: false };
        var lb = st.owned ? st.lb : -1;
        var cx = xStart + j * stepX + cellW / 2;
        var cy = y + cellH / 2;
        var spin = (0.12 + cursor * 0.07) % 1;
        slots.push({
          row: row,
          thumb: thumb,
          lb: lb,
          cx: cx,
          cy: cy,
          mw: mw,
          mh: mh,
          spin: spin,
          rowIdx: ri,
          colIdx: j
        });
        cursor += 1;
      }
      y += stepY;
    }

    function drawShare15Slot(slot) {
      if (!slot.thumb) return;
      var fit = fitContain(slot.thumb.naturalWidth, slot.thumb.naturalHeight, slot.mw - 4, slot.mh - 4);
      var dw = fit.w;
      var dh = fit.h;
      var x0 = slot.cx - dw / 2;
      var y0 = slot.cy - dh / 2;
      if (slot.lb < 0) {
        var ghost = silhouetteUnit(slot.thumb, dw, dh);
        ctx.drawImage(ghost, x0, y0);
      } else {
        ctx.drawImage(slot.thumb, x0, y0, dw, dh);
      }
      if (slot.lb >= 0 && !(slot.row && isUltRow(slot.row))) {
        var pipH = Math.max(16, Math.min(26, (dw / 7) | 0));
        drawLbPipsTight(ctx, pipIcons, slot.lb, slot.cx, y0 + dh - pipH + 1, pipH);
      }
    }

    var drawBatch = 24;
    var drawn = 0;
    for (ri = pyramid.length - 1; ri >= 0; ri--) {
      for (var s = 0; s < slots.length; s++) {
        if (slots[s].rowIdx !== ri) continue;
        drawShare15Slot(slots[s]);
        drawn += 1;
        if (drawn % drawBatch === 0) {
          await new Promise(function (r) {
            if (typeof requestAnimationFrame === 'function') requestAnimationFrame(function () {
              r();
            });
            else setTimeout(r, 0);
          });
        }
      }
    }

    /* Top-right hangar — right of every unit that intersects this band */
    var jTop = headerH + 6;
    var jH = Math.min(Math.round(stepY * 2.4 + cellH * 0.35), 300);
    var jBottom = jTop + jH;
    var clearRight = originX;
    var yScan = headerH + edge / 2;
    for (ri = 0; ri < pyramid.length; ri++) {
      var rowTop = yScan;
      var rowBot = yScan + cellH;
      if (rowBot > jTop && rowTop < jBottom) {
        var rc = pyramid[ri];
        var rSpan = (rc - 1) * stepX + cellW;
        var rRight = originX + (contentW - rSpan) / 2 + rSpan;
        if (rRight > clearRight) clearRight = rRight;
      }
      yScan += stepY;
    }
    var jBoxX = Math.round(clearRight + 14);
    var jBoxW = Math.max(140, W - pad - jBoxX);
    drawShareJourneyBanner(ctx, journeyArt, W, jTop, jH, {
      boxX: jBoxX,
      boxW: jBoxW,
      wFrac: 1,
      maxW: jBoxW,
      hFrac: 1,
      minH: 120,
      maxH: jH,
      alpha: 1
    });

    var footY = H - padBot + 8;
    ctx.strokeStyle = '#1e293b';
    ctx.beginPath();
    ctx.moveTo(pad, footY);
    ctx.lineTo(W - pad, footY);
    ctx.stroke();
    ctx.fillStyle = '#00d4ff';
    ctx.font = uiCanvasFont(14, 'bold');
    var foot = siteUrl().replace(/^https?:\/\//, '');
    var footIcon = 16;
    var footGap = 6;
    var footTextX = pad;
    if (langIcon) {
      ctx.drawImage(langIcon, pad, footY + 12, footIcon, footIcon);
      footTextX = pad + footIcon + footGap;
    }
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    ctx.fillText(foot, footTextX, footY + 14);

    return canvas;
  }

  function setSaveFanOpen(open, instant) {
    var fan = document.getElementById('colSaveFan');
    var btn = document.getElementById('colSaveImage');
    var menu = document.getElementById('colSaveFanMenu');
    var bar = document.querySelector('.collections-share-bar');
    if (!fan) return;
    if (instant) fan.classList.add('col-save-fan--snap');
    else fan.classList.remove('col-save-fan--snap');
    if (open) {
      if (menu) {
        menu.hidden = false;
        menu.setAttribute('aria-label', t('save_image_choose'));
      }
      fan.classList.add('is-open');
      if (bar) bar.classList.add('is-save-picking');
      if (btn) {
        btn.textContent = t('save_image_choose');
        btn.setAttribute('aria-expanded', 'true');
      }
      if (instant) {
        void fan.offsetWidth;
        fan.classList.remove('col-save-fan--snap');
      }
    } else {
      fan.classList.remove('is-open');
      if (bar) bar.classList.remove('is-save-picking');
      if (btn) {
        btn.textContent = t('save_image');
        btn.setAttribute('aria-expanded', 'false');
      }
      if (instant) {
        if (menu) menu.hidden = true;
        void fan.offsetWidth;
        fan.classList.remove('col-save-fan--snap');
      } else if (menu) {
        window.setTimeout(function () {
          if (!fan.classList.contains('is-open')) menu.hidden = true;
        }, 280);
      }
    }
  }

  function closePreviewModal() {
    var modal = document.getElementById('colPreviewModal');
    if (modal) modal.hidden = true;
  }

  async function saveAsImage(btn, mode) {
    var exportMode =
      mode === '15' && state.type !== 'supporters' ? '15' : 'regular';
    var original = t('save_image');
    if (btn) {
      btn.disabled = true;
      btn.textContent = t('generating');
    }
    var objectUrl = '';
    try {
      var canvas =
        exportMode === '15' ? await generateShareImage15() : await generateShareImage();
      /* toBlob is async — avoids long main-thread freeze of toDataURL on tall reports */
      var blob = await canvasToPngBlob(canvas);
      objectUrl = URL.createObjectURL(blob);
      var img = document.getElementById('colPreviewImg');
      var link = document.getElementById('colDownloadLink');
      var modal = document.getElementById('colPreviewModal');
      if (img) {
        if (img.dataset && img.dataset.objectUrl) {
          try {
            URL.revokeObjectURL(img.dataset.objectUrl);
          } catch (_) {}
        }
        img.src = objectUrl;
        if (img.dataset) img.dataset.objectUrl = objectUrl;
      }
      if (link) {
        link.href = objectUrl;
        link.download =
          'ggendb-collections-' +
          (exportMode === '15' ? '15-' : 'report-') +
          state.type +
          '-' +
          String(computeStats(statsRows()).pct).replace('.', '_') +
          (state.type === 'units' ? (state.includeUlt ? '_ult' : '_nult') : '') +
          '_' +
          'pct.png';
        link.textContent = t('download');
      }
      if (modal) modal.hidden = false;
      if (link) {
        try {
          link.click();
        } catch (_) {}
      }
      maybeAutoSubmitCensus();
    } catch (err) {
      if (objectUrl) {
        try {
          URL.revokeObjectURL(objectUrl);
        } catch (_) {}
      }
      window.alert(t('save_fail', { err: err && err.message ? err.message : err }));
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = original;
      }
    }
  }

  function loadUsername() {
    try {
      return String(localStorage.getItem(USERNAME_KEY) || '').trim().slice(0, 32);
    } catch (e) {
      return '';
    }
  }

  function saveUsername(raw) {
    var name = String(raw || '')
      .replace(/[\r\n\t]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 32);
    try {
      if (name) localStorage.setItem(USERNAME_KEY, name);
      else localStorage.removeItem(USERNAME_KEY);
    } catch (e) {}
    var input = document.getElementById('colUsername');
    if (input && input.value !== name) input.value = name;
    return name;
  }

  function currentUsername() {
    var input = document.getElementById('colUsername');
    return saveUsername(input ? input.value : loadUsername());
  }

  function canvasToPngBlob(canvas) {
    return new Promise(function (resolve, reject) {
      try {
        canvas.toBlob(
          function (blob) {
            if (blob) resolve(blob);
            else reject(new Error('toBlob failed'));
          },
          'image/png'
        );
      } catch (err) {
        reject(err);
      }
    });
  }

  function downloadBlob(blob, fileName) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 2500);
  }

  async function tryShareWithImage(text, file) {
    if (!navigator.share || typeof navigator.canShare !== 'function') return false;
    var payloads = [
      { files: [file], text: text, title: t('report_title') },
      { files: [file], text: text },
      { files: [file] }
    ];
    for (var i = 0; i < payloads.length; i++) {
      try {
        if (!navigator.canShare(payloads[i])) continue;
        await navigator.share(payloads[i]);
        return true;
      } catch (err) {
        if (err && err.name === 'AbortError') throw err;
      }
    }
    return false;
  }

  async function tryCopyImage(blob) {
    if (!navigator.clipboard || typeof ClipboardItem === 'undefined') return false;
    try {
      await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
      return true;
    } catch (_) {
      return false;
    }
  }


  function ownedBagsForShare() {
    function clean(bag) {
      var out = {};
      Object.keys(bag || {}).forEach(function (id) {
        var lb = bag[id] | 0;
        if (lb >= 0 && lb <= MAX_LB) out[String(id)] = lb;
      });
      return out;
    }
    function cleanUltAlt(bag, units) {
      var out = {};
      Object.keys(bag || {}).forEach(function (id) {
        if (!(String(id) in (units || {}))) return;
        /* Persist 0 = Alt off, 50, 100 */
        out[String(id)] = normUltAltLv(bag[id]);
      });
      return out;
    }
    var u = clean(state.owned.units);
    var ua = cleanUltAlt(state.owned.ult_alt, u);
    var out = {
      v: 1,
      u: u,
      s: clean(state.owned.supporters),
      n: currentUsername() || undefined
    };
    if (Object.keys(ua).length) out.ua = ua;
    return out;
  }

  function readSaveSlots() {
    try {
      var a = JSON.parse(localStorage.getItem(SAVES_KEY) || 'null');
      if (!Array.isArray(a) || a.length < SAVE_SLOT_COUNT) throw 0;
      return a.slice(0, SAVE_SLOT_COUNT).map(function (x, i) {
        return {
          name: String((x && x.name) || '').trim() || t('default_save_name', { i: i + 1 }),
          data: x && x.data && typeof x.data === 'object' ? x.data : null,
          code: x && x.code ? String(x.code) : ''
        };
      });
    } catch (_) {
      return Array.from({ length: SAVE_SLOT_COUNT }, function (_, i) {
        return { name: t('default_save_name', { i: i + 1 }), data: null, code: '' };
      });
    }
  }

  function writeSaveSlots(arr) {
    try {
      localStorage.setItem(SAVES_KEY, JSON.stringify(arr));
    } catch (_) {}
  }

  function renderSaveSlots() {
    var host = document.getElementById('colSavesList');
    if (!host) return;
    var overlay = document.getElementById('colMaxCpOverlay');
    if (overlay && host.contains(overlay) && overlay.parentNode) {
      overlay.parentNode.insertBefore(overlay, host.nextSibling);
    }
    var slots = readSaveSlots();
    host.innerHTML = slots
      .map(function (slot, i) {
        var codeNote =
          slot.data && slot.code
            ? '<span class="collections-save-code" title="' +
              esc(String(slot.code)) +
              '">' +
              esc(String(slot.code)) +
              '</span>'
            : '';
        return (
          '<div class="collections-save-row" data-slot="' +
          i +
          '">' +
          '<span class="collections-save-idx">' +
          (i + 1) +
          '.</span>' +
          '<input type="text" maxlength="80" value="' +
          esc(slot.name) +
          '" data-save-name="' +
          i +
          '" placeholder="' +
          esc(t('save_slot_ph')) +
          '" aria-label="' +
          esc(t('save_slot_ph')) +
          '">' +
          codeNote +
          (slot.data && slotCanMaxCp(slot.data)
            ? '<button type="button" class="collections-btn collections-btn--maxcp" data-save-maxcp="' +
              i +
              '" title="' +
              esc(t('maxcp_shortcut_tip')) +
              '">' +
              maxCpIconHtml() +
              '<span>' +
              esc(t('maxcp_shortcut')) +
              '</span></button>'
            : '') +
          '<button type="button" class="collections-btn" data-save-clear="' +
          i +
          '">' +
          esc(t('clear_slot')) +
          '</button>' +
          '<button type="button" class="collections-btn" data-save-load="' +
          i +
          '">' +
          esc(t('load_slot')) +
          '</button>' +
          '</div>'
        );
      })
      .join('');
    placeMaxCpAsk();
  }

  function refreshShareSaveSlotOptions(preferredIdx) {
    var sel = document.getElementById('colShareSaveSlot');
    if (!sel) return;
    var slots = readSaveSlots();
    var pick = preferredIdx;
    if (pick == null || pick < 0 || pick >= SAVE_SLOT_COUNT) {
      pick = 0;
      for (var i = 0; i < slots.length; i++) {
        if (!slots[i].data) {
          pick = i;
          break;
        }
      }
    }
    sel.innerHTML = slots
      .map(function (slot, i) {
        var label = t('slot_label', {
          i: i + 1,
          name: slot.data ? slot.name : t('slot_empty')
        });
        return (
          '<option value="' +
          i +
          '"' +
          (i === pick ? ' selected' : '') +
          '>' +
          esc(label) +
          '</option>'
        );
      })
      .join('');
  }

  function hideShareSavePrompt() {
    state.pendingShare = null;
    var panel = document.getElementById('colShareSavePrompt');
    if (panel) panel.hidden = true;
  }

  function showShareSavePrompt(code, payload) {
    state.pendingShare = { code: code, payload: payload };
    var panel = document.getElementById('colShareSavePrompt');
    var nameInput = document.getElementById('colShareSaveName');
    if (nameInput) {
      nameInput.value =
        (payload && payload.n) || currentUsername() || nameInput.value || '';
    }
    refreshShareSaveSlotOptions();
    if (panel) {
      panel.hidden = false;
      if (nameInput) {
        nameInput.focus();
        nameInput.select();
      }
    }
  }

  function slotOwnedCount(data) {
    if (!data || typeof data !== 'object') return 0;
    var c = slotUnitSuppCounts(data);
    return c.units + c.supporters;
  }

  function slotUnitSuppCounts(data) {
    if (!data || typeof data !== 'object') return { units: 0, supporters: 0 };
    return {
      units: Object.keys(data.u || data.units || {}).length,
      supporters: Object.keys(data.s || data.supporters || {}).length
    };
  }

  function slotCanMaxCp(data) {
    var c = slotUnitSuppCounts(data);
    return c.units >= 5 && c.supporters >= 1;
  }

  var MAXCP_ICON = '/static/images/UI/Profile/profile_achievements_list_icon_enhance.webp';

  function maxCpIconUrl() {
    return imgUrl(MAXCP_ICON);
  }

  function maxCpIconHtml(cls) {
    return (
      '<img class="' +
      (cls || 'collections-maxcp-ic') +
      '" src="' +
      esc(maxCpIconUrl()) +
      '" alt="" width="20" height="14" decoding="async">'
    );
  }

  function parkMaxCpAsk() {
    var overlay = document.getElementById('colMaxCpOverlay');
    var host = document.getElementById('colSavesList');
    if (!overlay || !host || !host.parentNode) return;
    if (overlay.parentNode !== host.parentNode || overlay.previousElementSibling !== host) {
      host.parentNode.insertBefore(overlay, host.nextSibling);
    }
  }

  function placeMaxCpAsk() {
    var overlay = document.getElementById('colMaxCpOverlay');
    if (!overlay) return;
    document.querySelectorAll('.collections-save-row.is-maxcp-ask').forEach(function (row) {
      row.classList.remove('is-maxcp-ask');
    });
    if (overlay.hidden || !overlay.classList.contains('is-open')) {
      parkMaxCpAsk();
      return;
    }
    var idx = overlay.getAttribute('data-maxcp-idx');
    var row = idx != null ? document.querySelector('.collections-save-row[data-slot="' + String(idx) + '"]') : null;
    if (row) {
      row.classList.add('is-maxcp-ask');
      if (overlay.previousElementSibling !== row) row.after(overlay);
    } else {
      parkMaxCpAsk();
    }
  }

  function syncMaxCpAskUi() {
    var overlay = document.getElementById('colMaxCpOverlay');
    if (!overlay) return;
    var title = document.getElementById('colMaxCpAskTitle');
    if (title) title.textContent = t('maxcp_ask');
    var body = document.getElementById('colMaxCpAskBody');
    if (body) body.textContent = t('maxcp_ask_body');
    var yes = document.getElementById('colMaxCpAskYes');
    if (yes) yes.textContent = t('maxcp_ask_yes');
    var no = document.getElementById('colMaxCpAskNo');
    if (no) no.textContent = t('maxcp_ask_no');
    var close = document.getElementById('colMaxCpAskClose');
    if (close) close.setAttribute('aria-label', t('close') || t('alipay_close') || 'Close');
    var img = overlay.querySelector('.col-maxcp-modal-ic');
    if (img) img.src = maxCpIconUrl();
    placeMaxCpAsk();
  }

  function hideMaxCpAsk() {
    var overlay = document.getElementById('colMaxCpOverlay');
    if (!overlay) return;
    overlay.classList.remove('is-open');
    overlay.classList.remove('is-pop');
    overlay.classList.remove('active');
    overlay.hidden = true;
    overlay.setAttribute('aria-hidden', 'true');
    overlay.removeAttribute('data-maxcp-idx');
    parkMaxCpAsk();
    document.querySelectorAll('.collections-save-row.is-maxcp-ask').forEach(function (row) {
      row.classList.remove('is-maxcp-ask');
    });
    document.removeEventListener('keydown', onMaxCpAskEsc, true);
  }

  function onMaxCpAskEsc(ev) {
    if (ev && ev.key === 'Escape') {
      ev.preventDefault();
      hideMaxCpAsk();
    }
  }

  function goToTeamBuilderWithSlot(idx) {
    try {
      localStorage.setItem('ggen_tb_collections_slot', String(idx));
    } catch (_) {}
    try {
      sessionStorage.setItem('ggen_tb_autorun_maxcp', '1');
    } catch (_) {}
    window.location.href =
      '/tb?syncSlot=' + encodeURIComponent(idx) + '&maxcp=1';
  }

  function showMaxCpAsk(idx) {
    var slots = readSaveSlots();
    var slot = slots[idx];
    if (!slot || !slotCanMaxCp(slot.data)) return;
    var overlay = document.getElementById('colMaxCpOverlay');
    if (!overlay) return;
    overlay.setAttribute('data-maxcp-idx', String(idx));
    var saves = document.getElementById('colSaves');
    if (saves) saves.open = true;
    overlay.hidden = false;
    overlay.classList.remove('is-open');
    overlay.classList.remove('is-pop');
    overlay.classList.remove('active');
    void overlay.offsetWidth;
    overlay.classList.add('is-open');
    overlay.classList.add('is-pop');
    overlay.classList.add('active');
    overlay.setAttribute('aria-hidden', 'false');
    syncMaxCpAskUi();
    document.addEventListener('keydown', onMaxCpAskEsc, true);
    try {
      overlay.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    } catch (_) {}
  }

  function wireMaxCpAsk() {
    var overlay = document.getElementById('colMaxCpOverlay');
    if (!overlay || overlay._colMaxCpWired) return;
    overlay._colMaxCpWired = true;
    var close = document.getElementById('colMaxCpAskClose');
    if (close) close.addEventListener('click', hideMaxCpAsk);
    var no = document.getElementById('colMaxCpAskNo');
    if (no) no.addEventListener('click', hideMaxCpAsk);
    var yes = document.getElementById('colMaxCpAskYes');
    if (yes) {
      yes.addEventListener('click', function () {
        var raw = overlay.getAttribute('data-maxcp-idx');
        var idx = parseInt(raw, 10);
        hideMaxCpAsk();
        if (idx >= 0 && idx < SAVE_SLOT_COUNT) goToTeamBuilderWithSlot(idx);
      });
    }
  }

  function confirmShareSave() {
    var pending = state.pendingShare;
    if (!pending || !pending.payload) return;
    var nameInput = document.getElementById('colShareSaveName');
    var sel = document.getElementById('colShareSaveSlot');
    var name = nameInput ? String(nameInput.value || '').trim() : '';
    if (!name) {
      var statusNeed = document.getElementById('colStatus');
      if (statusNeed) statusNeed.textContent = t('share_save_need_name');
      if (nameInput) nameInput.focus();
      return;
    }
    var idx = sel ? parseInt(sel.value, 10) : 0;
    if (!(idx >= 0 && idx < SAVE_SLOT_COUNT)) idx = 0;
    var slots = readSaveSlots();
    var nextData = {
      v: 1,
      u: pending.payload.u || {},
      s: pending.payload.s || {}
    };
    if (pending.payload.ua && typeof pending.payload.ua === 'object') {
      nextData.ua = pending.payload.ua;
    }
    var prev = slots[idx] && slots[idx].data;
    var oldN = slotOwnedCount(prev);
    var newN = slotOwnedCount(nextData);
    if (oldN > 0 && newN > 0 && oldN !== newN) {
      var msg = t('share_save_overwrite_confirm', { name: name, old: oldN, neu: newN });
      if (!window.confirm(msg)) return;
    }
    slots[idx] = {
      name: name,
      data: nextData,
      code: pending.code || ''
    };
    writeSaveSlots(slots);
    renderSaveSlots();
    var saves = document.getElementById('colSaves');
    if (saves) saves.open = true;
    hideShareSavePrompt();
    var status = document.getElementById('colStatus');
    if (status) {
      status.textContent = t('share_save_ok', {
        name: name,
        i: idx + 1,
        code: pending.code || ''
      });
    }
    if (slotCanMaxCp(nextData)) showMaxCpAsk(idx);
  }

  function persistSaveSlotName(i, name) {
    var slots = readSaveSlots();
    if (!slots[i]) return;
    slots[i].name = String(name || '').trim() || t('default_save_name', { i: i + 1 });
    writeSaveSlots(slots);
  }

  function saveCollectionSlot(i) {
    var slots = readSaveSlots();
    if (!slots[i]) return;
    var input = document.querySelector('[data-save-name="' + i + '"]');
    var name =
      (input && String(input.value || '').trim()) ||
      slots[i].name ||
      t('default_save_name', { i: i + 1 });
    var payload = ownedBagsForShare();
    var nextData = { v: 1, u: payload.u || {}, s: payload.s || {} };
    if (payload.ua && typeof payload.ua === 'object') nextData.ua = payload.ua;
    var oldN = slotOwnedCount(slots[i].data);
    var newN = slotOwnedCount(nextData);
    if (oldN > 0 && newN > 0 && oldN !== newN) {
      var msg = t('share_save_overwrite_confirm', { name: name, old: oldN, neu: newN });
      if (!window.confirm(msg)) return;
    }
    slots[i] = {
      name: name,
      data: nextData,
      code: slots[i].code || ''
    };
    writeSaveSlots(slots);
    renderSaveSlots();
    var status = document.getElementById('colStatus');
    if (status) status.textContent = t('save_slot_ok', { name: name });
    if (slotCanMaxCp(nextData)) showMaxCpAsk(i);
  }

  function loadCollectionSlot(i) {
    var slots = readSaveSlots();
    var slot = slots[i];
    if (!slot || !slot.data) {
      var statusEmpty = document.getElementById('colStatus');
      if (statusEmpty) statusEmpty.textContent = t('load_slot_empty');
      return;
    }
    var name = slot.name || t('default_save_name', { i: i + 1 });
    if (!window.confirm(t('load_slot_confirm', { name: name }))) return;
    var payload = { v: 1, u: slot.data.u || {}, s: slot.data.s || {}, ua: slot.data.ua || {} };
    var n = countOwnedInPayload(payload);
    state.owned = {
      units: Object.assign({}, payload.u || {}),
      supporters: Object.assign({}, payload.s || {}),
      ult_alt: Object.assign({}, payload.ua || {})
    };
    saveOwned();
    refresh();
    if (slot.code) {
      var codeInput = document.getElementById('colShareCode');
      if (codeInput) codeInput.value = slot.code;
    }
    var status = document.getElementById('colStatus');
    if (status) status.textContent = t('load_slot_ok', { name: name, n: n });
  }

  function clearCollectionSlot(i) {
    var slots = readSaveSlots();
    if (!slots[i]) return;
    var input = document.querySelector('[data-save-name="' + i + '"]');
    var name =
      (input && String(input.value || '').trim()) ||
      slots[i].name ||
      t('default_save_name', { i: i + 1 });
    slots[i] = { name: name, data: null, code: '' };
    writeSaveSlots(slots);
    renderSaveSlots();
    refreshShareSaveSlotOptions();
    var status = document.getElementById('colStatus');
    if (status) status.textContent = t('clear_slot_ok', { i: i + 1 });
  }

  function wireSaveSlots() {
    var host = document.getElementById('colSavesList');
    if (!host || host._colSavesWired) return;
    host._colSavesWired = true;
    host.addEventListener('click', function (ev) {
      var tEl = ev.target;
      if (!tEl) return;
      if (tEl.nodeType !== 1 && tEl.parentElement) tEl = tEl.parentElement;
      if (!tEl.closest) return;
      var writeBtn = tEl.closest('[data-save-write]');
      var loadBtn = tEl.closest('[data-save-load]');
      var clearBtn = tEl.closest('[data-save-clear]');
      var maxBtn = tEl.closest('[data-save-maxcp]');
      if (writeBtn) saveCollectionSlot(parseInt(writeBtn.getAttribute('data-save-write'), 10));
      else if (loadBtn) loadCollectionSlot(parseInt(loadBtn.getAttribute('data-save-load'), 10));
      else if (clearBtn) clearCollectionSlot(parseInt(clearBtn.getAttribute('data-save-clear'), 10));
      else if (maxBtn) showMaxCpAsk(parseInt(maxBtn.getAttribute('data-save-maxcp'), 10));
    });
    host.addEventListener('change', function (ev) {
      var tEl = ev.target;
      if (!tEl || !tEl.getAttribute) return;
      var ni = tEl.getAttribute('data-save-name');
      if (ni != null) persistSaveSlotName(parseInt(ni, 10), tEl.value);
    });
    wireMaxCpAsk();
    var confirmBtn = document.getElementById('colShareSaveConfirm');
    if (confirmBtn) {
      confirmBtn.addEventListener('click', function () {
        confirmShareSave();
      });
    }
    var skipBtn = document.getElementById('colShareSaveSkip');
    if (skipBtn) {
      skipBtn.addEventListener('click', function () {
        hideShareSavePrompt();
      });
    }
    var nameEl = document.getElementById('colShareSaveName');
    if (nameEl) {
      nameEl.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') {
          ev.preventDefault();
          confirmShareSave();
        }
      });
    }
  }

  function countOwnedInPayload(payload) {
    if (!payload) return 0;
    return Object.keys(payload.u || {}).length + Object.keys(payload.s || {}).length;
  }

  function applySharePayload(payload) {
    if (!payload || payload.v !== 1) return 0;
    var n = countOwnedInPayload(payload);
    if (!n) return 0;
    if (!window.confirm(t('share_import_confirm'))) return -1;
    state.owned = {
      units: Object.assign({}, payload.u || {}),
      supporters: Object.assign({}, payload.s || {}),
      ult_alt: Object.assign({}, payload.ua || {})
    };
    saveOwned();
    if (payload.n) saveUsername(payload.n);
    refresh();
    return n;
  }

  function encodeLongShareCodeC1(payload) {
    var json = JSON.stringify({
      v: 1,
      u: payload.u || {},
      s: payload.s || {},
      ua: payload.ua || undefined,
      n: payload.n || undefined
    });
    var b64 =
      typeof btoa === 'function'
        ? btoa(unescape(encodeURIComponent(json)))
            .replace(/\+/g, '-')
            .replace(/\//g, '_')
            .replace(/=+$/, '')
        : '';
    return b64 ? 'C1.' + b64 : '';
  }

  function bytesToB64url(u8) {
    var bin = '';
    var chunk = 0x8000;
    for (var i = 0; i < u8.length; i += chunk) {
      bin += String.fromCharCode.apply(null, u8.subarray(i, i + chunk));
    }
    return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function b64urlToBytes(b64url) {
    var b64 = String(b64url || '').replace(/-/g, '+').replace(/_/g, '/');
    while (b64.length % 4) b64 += '=';
    var bin = atob(b64);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  async function encodeLongShareCode(payload) {
    var json = JSON.stringify({
      v: 1,
      u: payload.u || {},
      s: payload.s || {},
      ua: payload.ua || undefined,
      n: payload.n || undefined
    });
    try {
      if (typeof CompressionStream !== 'undefined' && typeof TextEncoder !== 'undefined') {
        var enc = new TextEncoder().encode(json);
        var stream = new Blob([enc]).stream().pipeThrough(new CompressionStream('deflate-raw'));
        var buf = await new Response(stream).arrayBuffer();
        var b64 = bytesToB64url(new Uint8Array(buf));
        if (b64) {
          var c2 = 'C2.' + b64;
          var c1 = encodeLongShareCodeC1(payload);
          // Prefer shorter of C2/C1 when both exist.
          if (!c1 || c2.length <= c1.length) return c2;
          return c1;
        }
      }
    } catch (_) {}
    return encodeLongShareCodeC1(payload);
  }

  async function decodeLongShareCode(raw) {
    var s = String(raw || '')
      .replace(/^[\s"']+|[\s"']+$/g, '')
      .replace(/\s+/g, '');
    try {
      if (s.indexOf('C2.') === 0 && typeof DecompressionStream !== 'undefined') {
        var packed = b64urlToBytes(s.slice(3));
        var stream = new Blob([packed]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
        var text = await new Response(stream).text();
        var o2 = JSON.parse(text);
        if (!o2 || o2.v !== 1) return null;
        return { v: 1, u: o2.u || {}, s: o2.s || {}, n: o2.n };
      }
      if (s.indexOf('C1.') !== 0) return null;
      var b64 = s.slice(3).replace(/-/g, '+').replace(/_/g, '/');
      while (b64.length % 4) b64 += '=';
      var bin = atob(b64);
      var json;
      try {
        json = decodeURIComponent(escape(bin));
      } catch (_) {
        json = bin;
      }
      var o = JSON.parse(json);
      if (!o || o.v !== 1) return null;
      return { v: 1, u: o.u || {}, s: o.s || {}, n: o.n };
    } catch (_) {
      return null;
    }
  }

  function normalizeShortCode(raw) {
    return String(raw || '')
      .trim()
      .toUpperCase()
      .replace(/[^0-9A-Z]/g, '')
      .replace(/O/g, '0')
      .replace(/[IL]/g, '1');
  }

  async function mintShortShareCode(payload) {
    var res = await fetch('/api/collections/share', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ payload: payload })
    });
    var data = await res.json().catch(function () {
      return null;
    });
    if (!res.ok || !data || !data.code) {
      throw new Error((data && (data.error || data.detail)) || 'HTTP ' + res.status);
    }
    return String(data.code);
  }

  async function fetchShortSharePayload(code) {
    var res = await fetch('/api/collections/share/' + encodeURIComponent(code), {
      credentials: 'same-origin'
    });
    var data = await res.json().catch(function () {
      return null;
    });
    if (!res.ok || !data || !data.payload) return null;
    return data.payload;
  }

  async function copyShareCode(btn) {
    var status = document.getElementById('colStatus');
    var original = btn ? btn.textContent : '';
    if (btn) {
      btn.disabled = true;
      btn.textContent = t('generating');
    }
    try {
      var payload = ownedBagsForShare();
      if (!countOwnedInPayload(payload)) {
        if (status) status.textContent = t('share_import_fail');
        return;
      }
      var code = '';
      try {
        code = await mintShortShareCode(payload);
      } catch (err) {
        code = await encodeLongShareCode(payload);
        if (!code) throw err;
      }
      var input = document.getElementById('colShareCode');
      if (input) input.value = code;
      try {
        await navigator.clipboard.writeText(code);
      } catch (_) {}
      if (status) status.textContent = t('share_code_copied');
      try {
        var u = new URL(location.href);
        u.searchParams.set('code', code);
        history.replaceState(null, '', u.pathname + u.search + u.hash);
      } catch (_) {}
      showShareSavePrompt(code, payload);
      maybeAutoSubmitCensus();
    } catch (err) {
      if (status) {
        status.textContent = t('share_code_fail', {
          err: (err && err.message) || String(err || 'error')
        });
      }
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = original || t('copy_share_code');
      }
    }
  }

  async function importShareCode() {
    var status = document.getElementById('colStatus');
    var input = document.getElementById('colShareCode');
    var raw = input ? input.value : '';
    var shortCode = '';
    var payload = await decodeLongShareCode(raw);
    if (!payload) {
      var short = normalizeShortCode(raw);
      if (short.length === 6 || short.length === 8) {
        shortCode = short;
        payload = await fetchShortSharePayload(short);
      }
    }
    if (!payload) {
      if (status) status.textContent = t('share_import_fail');
      return;
    }
    var n = applySharePayload(payload);
    if (n < 0) return;
    if (n === 0) {
      if (status) status.textContent = t('share_import_fail');
      return;
    }
    if (status) status.textContent = t('share_import_ok', { n: n });
    flashSuccessCheck();
    // TB Sync / Max CP read saved slots only — force naming the imported bag now.
    showShareSavePrompt(shortCode || '', {
      v: 1,
      u: payload.u || {},
      s: payload.s || {},
      ua: payload.ua || undefined,
      n: payload.n || undefined
    });
  }

  async function maybeImportShareCodeFromUrl() {
    try {
      var u = new URL(location.href);
      var code = u.searchParams.get('code') || u.searchParams.get('c') || '';
      if (!code) return;
      var input = document.getElementById('colShareCode');
      if (input) input.value = code;
      await importShareCode();
    } catch (_) {}
  }

  function censusClientKey() {
    var key = '';
    try {
      key = localStorage.getItem('ggen_collections_census_ck') || '';
    } catch (_) {}
    if (key && key.length >= 16 && key.length <= 64) return key;
    try {
      if (window.crypto && typeof crypto.randomUUID === 'function') {
        key = 'ck_' + crypto.randomUUID().replace(/-/g, '');
      } else {
        key = 'ck_' + String(Date.now()) + '_' + Math.random().toString(36).slice(2) + Math.random().toString(36).slice(2);
      }
      localStorage.setItem('ggen_collections_census_ck', key);
    } catch (_) {}
    return key;
  }

  function catalogNameById(id) {
    var row = catalogRowById(id);
    if (row && row.name) return row.name;
    return String(id);
  }

  function renderCensusHist(rows, snapshots) {
    var host = document.getElementById('colCensusHist');
    if (!host) return;
    var max = 1;
    (rows || []).forEach(function (r) {
      if ((r.count | 0) > max) max = r.count | 0;
    });
    if (!(snapshots > 0)) {
      host.innerHTML = '<p class="collections-census-empty">' + esc(t('census_empty')) + '</p>';
      return;
    }
    host.innerHTML = (rows || [])
      .map(function (r) {
        var pct = Math.max(0, Math.min(100, Math.round(((r.count | 0) / max) * 100)));
        return (
          '<div class="collections-census-hist-row">' +
          '<span class="collections-census-hist-lab">' +
          esc(String(r.lo) + '–' + String(r.hi) + '%') +
          '</span>' +
          '<div class="collections-census-bar"><i style="width:' +
          pct +
          '%"></i></div>' +
          '<span class="collections-census-count">' +
          esc(String(r.count | 0)) +
          '</span></div>'
        );
      })
      .join('');
  }

  function catalogRowById(id) {
    var sid = String(id);
    var lists = [activeList(), state.catalog.units || [], state.catalog.supporters || []];
    for (var L = 0; L < lists.length; L++) {
      var list = lists[L];
      for (var i = 0; i < list.length; i++) {
        var row = list[i];
        if (String(row.id) === sid) return row;
        if (isUltRow(row)) {
          var vids = ultVariantIds(row);
          if (vids.indexOf(sid) >= 0) return row;
        }
      }
    }
    return null;
  }

  function censusRankColor(t) {
    /* t=0 highest (UR gold→magenta→violet), t=1 least (muted slate) */
    var stops = [
      [255, 215, 0],
      [190, 24, 93],
      [168, 85, 247],
      [29, 78, 216],
      [71, 85, 105]
    ];
    var x = Math.max(0, Math.min(1, Number(t) || 0));
    var scaled = x * (stops.length - 1);
    var i = Math.floor(scaled);
    var f = scaled - i;
    if (i >= stops.length - 1) {
      var last = stops[stops.length - 1];
      return 'rgb(' + last[0] + ',' + last[1] + ',' + last[2] + ')';
    }
    var a = stops[i];
    var b = stops[i + 1];
    var r = Math.round(a[0] + (b[0] - a[0]) * f);
    var g = Math.round(a[1] + (b[1] - a[1]) * f);
    var bl = Math.round(a[2] + (b[2] - a[2]) * f);
    return 'rgb(' + r + ',' + g + ',' + bl + ')';
  }

  var censusTipPortal = null;
  var censusTipCol = null;

  function ensureCensusTipPortal() {
    if (censusTipPortal && censusTipPortal.isConnected) return censusTipPortal;
    censusTipPortal = document.createElement('div');
    censusTipPortal.className =
      'collections-census-vhist-detail collections-census-vhist-detail--portal';
    censusTipPortal.setAttribute('role', 'tooltip');
    censusTipPortal.setAttribute('aria-hidden', 'true');
    censusTipPortal.hidden = true;
    document.body.appendChild(censusTipPortal);
    return censusTipPortal;
  }

  function hideCensusTip() {
    censusTipCol = null;
    if (!censusTipPortal) return;
    censusTipPortal.classList.remove('is-open');
    censusTipPortal.hidden = true;
    censusTipPortal.setAttribute('aria-hidden', 'true');
  }

  function placeCensusTip(col) {
    if (!col || !col.isConnected) {
      hideCensusTip();
      return;
    }
    var src = col.querySelector('.collections-census-vhist-detail');
    if (!src) return;
    var card = ensureCensusTipPortal();
    if (censusTipCol !== col) {
      card.innerHTML = src.innerHTML;
      censusTipCol = col;
      /* Cloned tip imgs must not re-enter lazy deferral. */
      card.querySelectorAll('img').forEach(function (im) {
        try {
          im.loading = 'eager';
          if (im.getAttribute('fetchpriority') == null) im.setAttribute('fetchpriority', 'high');
        } catch (_) {}
      });
    }
    card.hidden = false;
    card.classList.add('is-open');
    card.setAttribute('aria-hidden', 'false');
    card.style.left = '0px';
    card.style.top = '0px';
    var rect = col.getBoundingClientRect();
    var cr = card.getBoundingClientRect();
    var pad = 8;
    var vw = window.innerWidth || document.documentElement.clientWidth || 0;
    var vh = window.innerHeight || document.documentElement.clientHeight || 0;
    var left = rect.left + rect.width / 2 - cr.width / 2;
    if (left < pad) left = pad;
    if (left + cr.width > vw - pad) left = Math.max(pad, vw - cr.width - pad);
    var top = rect.top - cr.height - 6;
    if (top < pad) top = rect.bottom + 6;
    if (top + cr.height > vh - pad) top = Math.max(pad, vh - cr.height - pad);
    card.style.left = Math.round(left) + 'px';
    card.style.top = Math.round(top) + 'px';
  }

  function renderCensusOwn(rows, snapshots) {
    var host = document.getElementById('colCensusOwn');
    if (!host) return;
    var list = (rows || []).slice();
    if (!(snapshots > 0) || !list.length) {
      hideCensusTip();
      host.innerHTML = '<p class="collections-census-empty">' + esc(t('census_empty')) + '</p>';
      return;
    }
    list.sort(function (a, b) {
      var ac = a.copies | 0;
      var bc = b.copies | 0;
      if (ac !== bc) return ac - bc;
      var ao = a.owned | 0;
      var bo = b.owned | 0;
      if (ao !== bo) return ao - bo;
      return String(a.id).localeCompare(String(b.id));
    });
    var maxPts = 1;
    list.forEach(function (r) {
      var c = r.copies | 0;
      if (c > maxPts) maxPts = c;
    });
    var yTop = maxPts;
    var yMid = Math.round(maxPts / 2);
    var n = list.length;
    var cols = list
      .map(function (r, idx) {
        var owned = r.owned | 0;
        var pts = r.copies | 0;
        var avg = Number(r.avg_copies != null ? r.avg_copies : 0) || 0;
        var h = Math.max(0, Math.min(100, Math.round((pts / maxPts) * 100)));
        var rankT = n <= 1 ? 0 : (n - 1 - idx) / (n - 1);
        var color = censusRankColor(rankT);
        var tip = t('census_own_tip', {
          pts: pts,
          owned: owned,
          avg: avg.toFixed(2)
        });
        var row = catalogRowById(r.id);
        var name = (row && row.name) || catalogNameById(r.id);
        var thum = row && row.thum ? imgUrl(row.thum) : '';
        /* Eager: tip markup is display:none until portal clone — lazy never loads,
           so hover waited on a cold CDN fetch every time (regression vs instant tip). */
        var img = thum
          ? '<img src="' +
            esc(thum) +
            '" alt="' +
            esc(name) +
            '" loading="eager" decoding="async" fetchpriority="low">'
          : '';
        if (thum) {
          try {
            var warm = new Image();
            warm.decoding = 'async';
            warm.src = thum;
          } catch (_) {}
        }
        return (
          '<div class="collections-census-vhist-col">' +
          '<div class="collections-census-vhist-barwrap">' +
          '<div class="collections-census-vhist-detail" aria-hidden="true">' +
          '<div class="collections-census-vhist-detail-thumb">' +
          img +
          '</div>' +
          '<div class="collections-census-vhist-detail-name">' +
          esc(name) +
          '</div>' +
          '<div class="collections-census-vhist-detail-meta">' +
          esc(tip) +
          '</div></div>' +
          '<div class="collections-census-vhist-bar" style="height:' +
          h +
          '%;background:' +
          color +
          ';box-shadow:0 0 0 1px rgba(255,255,255,.12)"></div></div>' +
          '<div class="collections-census-vhist-thumb">' +
          img +
          '</div>' +
          '<span class="collections-census-vhist-val">' +
          esc(String(pts)) +
          '</span></div>'
        );
      })
      .join('');
    host.innerHTML =
      '<div class="collections-census-vhist">' +
      '<div class="collections-census-vhist-yaxis" aria-hidden="true">' +
      '<span>' +
      esc(String(yTop)) +
      '</span><span>' +
      esc(String(yMid)) +
      '</span><span>0</span></div>' +
      '<div class="collections-census-vhist-scroll">' +
      '<div class="collections-census-vhist-bars">' +
      cols +
      '</div></div></div>';
    var ownTitle = document.getElementById('colCensusOwnTitle');
    if (ownTitle) ownTitle.textContent = t('census_own_title', { type: typeTitle() });
    host.setAttribute('aria-label', t('census_own_title', { type: typeTitle() }));
    hideCensusTip();
    bindCensusOwnBarHold(host);
  }

  function bindCensusOwnBarHold(host) {
    if (!host || host._censusHoldBound) return;
    host._censusHoldBound = 1;
    var holdTimer = null;
    var holdCol = null;
    var lastPtr = 'mouse';
    var clearHold = function () {
      if (holdTimer) {
        clearTimeout(holdTimer);
        holdTimer = null;
      }
      if (holdCol) {
        holdCol.classList.remove('is-hold');
        holdCol = null;
      }
      host.querySelectorAll('.collections-census-vhist-col.is-hold').forEach(function (el) {
        el.classList.remove('is-hold');
      });
      var hovered =
        lastPtr === 'mouse' ? host.querySelector('.collections-census-vhist-col:hover') : null;
      if (hovered) placeCensusTip(hovered);
      else hideCensusTip();
    };
    if (!host._censusTipFollow) {
      host._censusTipFollow = 1;
      var followTip = function () {
        if (censusTipCol && censusTipCol.isConnected) placeCensusTip(censusTipCol);
        else if (censusTipCol) hideCensusTip();
      };
      window.addEventListener('scroll', followTip, { passive: true, capture: true });
      window.addEventListener('resize', followTip);
    }
    host.addEventListener(
      'pointerover',
      function (e) {
        if (e.pointerType && e.pointerType !== 'mouse') return;
        var col = e.target && e.target.closest ? e.target.closest('.collections-census-vhist-col') : null;
        if (!col || !host.contains(col)) return;
        placeCensusTip(col);
      }
    );
    host.addEventListener('pointerout', function (e) {
      var col = e.target && e.target.closest ? e.target.closest('.collections-census-vhist-col') : null;
      if (!col || !host.contains(col)) return;
      var next = e.relatedTarget;
      if (next && col.contains(next)) return;
      if (col.classList.contains('is-hold')) return;
      if (censusTipCol === col) hideCensusTip();
    });
    host.addEventListener(
      'pointerdown',
      function (e) {
        var col = e.target && e.target.closest ? e.target.closest('.collections-census-vhist-col') : null;
        if (!col || !host.contains(col)) return;
        if (e.pointerType === 'mouse' && e.button !== 0) return;
        lastPtr = e.pointerType || 'mouse';
        clearHold();
        holdTimer = setTimeout(function () {
          holdTimer = null;
          holdCol = col;
          col.classList.add('is-hold');
          placeCensusTip(col);
        }, 420);
      },
      { passive: true }
    );
    host.addEventListener('pointerup', clearHold, { passive: true });
    host.addEventListener('pointercancel', clearHold, { passive: true });
    host.addEventListener(
      'pointermove',
      function (e) {
        if (!holdTimer) return;
        if (Math.abs(e.movementX || 0) + Math.abs(e.movementY || 0) > 10) clearHold();
      },
      { passive: true }
    );
    host.addEventListener('contextmenu', function (e) {
      if (e.target && e.target.closest && e.target.closest('.collections-census-vhist-col')) {
        e.preventDefault();
      }
    });
  }

  async function loadCensusStats() {
    var meta = document.getElementById('colCensusMeta');
    if (meta) meta.textContent = t('census_loading');
    try {
      var board = state.type === 'supporters' ? 'supporters' : 'units';
      var res = await fetch('/api/collections/census/stats?board=' + encodeURIComponent(board) + '&top=24', {
        credentials: 'same-origin'
      });
      var data = await res.json().catch(function () {
        return null;
      });
      if (!res.ok || !data) throw new Error('HTTP ' + res.status);
      renderCensusHist(data.possession_hist || [], data.snapshots | 0);
      renderCensusOwn(data.kit_owned_hist || data.most_owned || [], data.snapshots | 0);
      if (meta) {
        meta.textContent = t('census_meta', {
          n: data.snapshots | 0,
          board: board === 'supporters' ? t('supporters') : t('units')
        });
      }
    } catch (_) {
      renderCensusHist([], 0);
      renderCensusOwn([], 0);
      if (meta) meta.textContent = t('census_empty');
    }
  }

  async function submitCensus(btn, opts) {
    var quiet = !!(opts && opts.quiet);
    var meta = document.getElementById('colCensusMeta');
    var name = currentUsername();
    if (!name || name.length < 2) {
      if (!quiet) {
        if (meta) meta.textContent = t('census_need_name');
        var input = document.getElementById('colUsername');
        if (input) {
          input.focus();
          input.classList.add('is-need-name');
          setTimeout(function () {
            input.classList.remove('is-need-name');
          }, 1200);
        }
      }
      return false;
    }
    var hp = document.getElementById('colCensusHp');
    var original = btn ? btn.textContent : '';
    if (btn) {
      btn.disabled = true;
      btn.textContent = t('generating');
    }
    try {
      var payload = ownedBagsForShare();
      payload.n = name;
      var res = await fetch('/api/collections/census', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({
          client_key: censusClientKey(),
          name: name,
          payload: payload,
          website: hp ? hp.value : ''
        })
      });
      var data = await res.json().catch(function () {
        return null;
      });
      if (res.status === 409) {
        if (!quiet && meta) meta.textContent = t('census_name_taken');
        return false;
      }
      if (!res.ok || !data || !data.ok) {
        throw new Error((data && data.error) || 'HTTP ' + res.status);
      }
      if (!quiet && meta) {
        meta.textContent = t(data.updated ? 'census_updated' : 'census_ok', {
          name: data.name || name,
          n: data.snapshots | 0
        });
      }
      markCollectionsCensusSubmittedLocal();
      await loadCensusStats();
      return true;
    } catch (err) {
      if (!quiet && meta) {
        meta.textContent = t('census_fail', {
          err: (err && err.message) || String(err || 'error')
        });
      }
      return false;
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = original || t('census_submit');
      }
    }
  }

  function maybeAutoSubmitCensus() {
    var name = currentUsername();
    if (!name || name.length < 2) return;
    try {
      submitCensus(null, { quiet: true });
    } catch (_) {}
  }

  function wireCensusUi() {
    var btn = document.getElementById('colCensusSubmit');
    if (btn) {
      btn.disabled = false;
      btn.addEventListener('click', function () {
        submitCensus(btn);
      });
    }
    refreshCollectionsCensusNotice();
  }

  async function shareOnX(btn) {
    var name = currentUsername();
    if (!name) {
      var input = document.getElementById('colUsername');
      var statusNeed = document.getElementById('colStatus');
      if (statusNeed) statusNeed.textContent = t('share_need_name');
      if (input) {
        input.focus();
        input.classList.add('is-need-name');
        setTimeout(function () {
          input.classList.remove('is-need-name');
        }, 1200);
      }
      return;
    }
    var uSt = computeStats(unitStatsRows());
    var sSt = computeStats(state.catalog.supporters || []);
    var st = computeStats(statsRows());
    var text = t('share_body_named', {
      name: name,
      u_pct: uSt.pct,
      u_owned: uSt.owned,
      u_total: uSt.total,
      u_lb: uSt.lbTotal,
      u_lbMax: uSt.lbMax,
      s_pct: sSt.pct,
      s_owned: sSt.owned,
      s_total: sSt.total,
      s_lb: sSt.lbTotal,
      s_lbMax: sSt.lbMax,
      url: siteUrl()
    });
    var status = document.getElementById('colStatus');
    if (btn) {
      btn.disabled = true;
      btn.textContent = t('generating');
    }
    try {
      /* Units → anniversary (1.5) report; supporters stay Regular (no 1.5 layout yet) */
      var use15 = state.type !== 'supporters';
      var canvas = use15 ? await generateShareImage15() : await generateShareImage();
      var blob = await canvasToPngBlob(canvas);
      var fileName =
        'ggendb-collections-' +
        (use15 ? '15-' : 'report-') +
        state.type +
        '-' +
        st.pct +
        'pct.png';
      var file = new File([blob], fileName, { type: 'image/png' });

      try {
        if (await tryShareWithImage(text, file)) {
          if (status) status.textContent = t('share_done');
          maybeAutoSubmitCensus();
          return;
        }
      } catch (shareErr) {
        if (shareErr && shareErr.name === 'AbortError') {
          if (status) status.textContent = t('share_cancel');
          return;
        }
      }

      var copied = await tryCopyImage(blob);
      if (!copied) downloadBlob(blob, fileName);

      var intent = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(text);
      window.open(intent, '_blank', 'noopener,noreferrer');
      if (status) status.textContent = copied ? t('share_paste_hint') : t('share_attach_hint');
      maybeAutoSubmitCensus();
    } catch (err) {
      if (status) {
        status.textContent = t('share_fail', {
          err: (err && err.message) || String(err || 'error')
        });
      }
    } finally {
      if (btn) {
        btn.disabled = false;
        applyShareXBtnLabel(btn);
      }
    }
  }

  state.lang = normLang(state.lang);
  applyUiLang();
  try {
    bind();
  } catch (bindErr) {
    try {
      console.error('[collections] bind failed', bindErr);
    } catch (_) {}
  }
  /* Never block catalog load on sticky chrome — incomplete st used to throw on byRole. */
  try {
    syncPctSticky({ pct: 0, owned: 0, total: 0, maxed: 0, lbTotal: 0, lbMax: 0, limOwned: 0, limTotal: 0, byRole: {}, bySkill: {} });
  } catch (_) {}
  loadCatalog().then(function () {
    return maybeImportShareCodeFromUrl();
  }).then(function () {
    try {
      if (window.requestIdleCallback) {
        requestIdleCallback(function () {
          prefetchShareAssets();
        }, { timeout: 2500 });
      } else {
        setTimeout(prefetchShareAssets, 500);
      }
    } catch (_) {
      setTimeout(prefetchShareAssets, 500);
    }
    return loadCensusStats();
  });
})();
