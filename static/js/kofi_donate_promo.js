/**
 * Ko-fi donate promo — speech bubble near #kofiHeaderLink with a random portrait.
 * Portrait: 60% from latest Popup batch + win_g8500n00100_02; else rest of
 * images/Popup + original Maria (uniform within each bucket).
 * Shows 2 minutes after page load. Snoozed for 24h after close (X) or Ko-fi header click
 * on the same page visit — a full reload clears the snooze.
 */
(function (global) {
  'use strict';

  var KOFI_PROMO_DELAY_MS = 120000;
  var KOFI_PROMO_SNOOZE_MS = 24 * 60 * 60 * 1000;
  var LEGACY_KEYS = [
    'ggen_kofi_donate_promo_v1',
    'ggen_kofi_donate_promo_v2',
    'ggen_kofi_donate_promo_v3',
    'ggen_kofi_promo_engaged_ms_v2',
    'ggen_kofi_promo_snooze_until',
  ];
  var MARIA_IMG = '/static/images/UI/UI_TacticalTraining_Logo_maria.webp';
            /**
   * Weighted featured set (60%): latest Popup batch (win_g4200) + pinned win_g8500n00100_02.webp.
   * Must also exist in PROMO_POPUP_FILES. Sync script rewrites pool + featured.
   */
  var PROMO_POPUP_FEATURED_WEIGHT = 0.6;
  var PROMO_POPUP_FEATURED_FILES = [
    'win_g4200c00100_01.webp',
    'win_g4200c00100_02.webp',
    'win_g4200c00100_03.webp',
    'win_g4200c00101_01.webp',
    'win_g4200c00101_02.webp',
    'win_g4200c00101_03.webp',
    'win_g4200c00102_01.webp',
    'win_g4200c00102_02.webp',
    'win_g4200c00102_03.webp',
    'win_g4200c00103_01.webp',
    'win_g4200c00103_02.webp',
    'win_g4200c00103_03.webp',
    'win_g4200c00104_01.webp',
    'win_g4200c00104_02.webp',
    'win_g4200c00104_03.webp',
    'win_g4200c00200_01.webp',
    'win_g4200c00200_02.webp',
    'win_g4200c00200_03.webp',
    'win_g4200c00201_01.webp',
    'win_g4200c00201_02.webp',
    'win_g4200c00201_03.webp',
    'win_g4200c00202_01.webp',
    'win_g4200c00202_02.webp',
    'win_g4200c00202_03.webp',
    'win_g4200c00300_01.webp',
    'win_g4200c00300_02.webp',
    'win_g4200c00300_03.webp',
    'win_g4200c00301_01.webp',
    'win_g4200c00301_02.webp',
    'win_g4200c00301_03.webp',
    'win_g4200c00500_01.webp',
    'win_g4200c00500_02.webp',
    'win_g4200c00500_03.webp',
    'win_g4200c00503_01.webp',
    'win_g4200c00503_02.webp',
    'win_g4200c00503_03.webp',
    'win_g4200c00504_01.webp',
    'win_g4200c00504_02.webp',
    'win_g4200c00504_03.webp',
    'win_g4200c00600_01.webp',
    'win_g4200c00600_02.webp',
    'win_g4200c00600_03.webp',
    'win_g4200c00701_01.webp',
    'win_g4200c00701_02.webp',
    'win_g4200c00701_03.webp',
    'win_g4200c00702_01.webp',
    'win_g4200c00702_02.webp',
    'win_g4200c00702_03.webp',
    'win_g4200c00800_01.webp',
    'win_g4200c00800_02.webp',
    'win_g4200c00800_03.webp',
    'win_g4200c00801_01.webp',
    'win_g4200c00801_02.webp',
    'win_g4200c00801_03.webp',
    'win_g4200c00900_01.webp',
    'win_g4200c00900_02.webp',
    'win_g4200c00900_03.webp',
    'win_g4200c01100_02.webp',
    'win_g4200c01200_02.webp',
    'win_g4200c01400_01.webp',
    'win_g4200c01400_02.webp',
    'win_g4200c01400_03.webp',
    'win_g4200c01401_01.webp',
    'win_g4200c01401_02.webp',
    'win_g4200c01401_03.webp',
    'win_g4200c01501_01.webp',
    'win_g4200c01501_02.webp',
    'win_g4200c01501_03.webp',
    'win_g4200c01900_01.webp',
    'win_g4200c01900_02.webp',
    'win_g4200c01900_03.webp',
    'win_g4200c01901_01.webp',
    'win_g4200c01901_02.webp',
    'win_g4200c01901_03.webp',
    'win_g4200c01901_08.webp',
    'win_g4200c01902_01.webp',
    'win_g4200c01902_02.webp',
    'win_g4200c01902_03.webp',
    'win_g4200c02002_01.webp',
    'win_g4200c02002_02.webp',
    'win_g4200c02002_03.webp',
    'win_g4200c02101_01.webp',
    'win_g4200c02101_02.webp',
    'win_g4200c02101_03.webp',
    'win_g4200c02102_01.webp',
    'win_g4200c02102_02.webp',
    'win_g4200c02102_03.webp',
    'win_g4200c02200_01.webp',
    'win_g4200c02200_02.webp',
    'win_g4200c02200_03.webp',
    'win_g4200c02201_01.webp',
    'win_g4200c02201_02.webp',
    'win_g4200c02201_03.webp',
    'win_g4200c02300_01.webp',
    'win_g4200c02300_02.webp',
    'win_g4200c02300_03.webp',
    'win_g4200c02600_01.webp',
    'win_g4200c02600_02.webp',
    'win_g4200c02600_03.webp',
    'win_g4200c02601_01.webp',
    'win_g4200c02601_02.webp',
    'win_g4200c02601_03.webp',
    'win_g4200c02700_01.webp',
    'win_g4200c02700_02.webp',
    'win_g4200c02700_03.webp',
    'win_g4200c02900_01.webp',
    'win_g4200c02900_02.webp',
    'win_g4200c02900_03.webp',
    'win_g4200c03700_01.webp',
    'win_g4200c03700_02.webp',
    'win_g4200c03700_03.webp',
    'win_g4200c03800_01.webp',
    'win_g4200c03800_02.webp',
    'win_g4200c03800_03.webp',
    'win_g4200c03900_01.webp',
    'win_g4200c03900_02.webp',
    'win_g4200c03900_03.webp',
    'win_g4200c04000_01.webp',
    'win_g4200c04000_02.webp',
    'win_g4200c04000_03.webp',
    'win_g4200c04100_01.webp',
    'win_g4200c04100_02.webp',
    'win_g4200c04100_03.webp',
    'win_g4200n00100_01.webp',
    'win_g4200n00100_02.webp',
    'win_g4200n00100_03.webp',
    'win_g4200n00200_01.webp',
    'win_g4200n00200_02.webp',
    'win_g4200n00200_03.webp',
    'win_g4200n00300_01.webp',
    'win_g4200n00300_02.webp',
    'win_g4200n00300_03.webp',
    'win_g4200n00400_01.webp',
    'win_g4200n00400_02.webp',
    'win_g4200n00400_03.webp',
    'win_g4200n00500_01.webp',
    'win_g4200n00500_02.webp',
    'win_g4200n00500_03.webp',
    'win_g8500n00100_02.webp',
  ];
  /** Keep in sync with image_index.json → "images/Popup" (run scripts/sync_kofi_promo_popup_avatars.py). */
  var PROMO_POPUP_FILES = [
    'sd_story_event_shop_gm.webp',
    'win_g0010c00403_01.webp',
    'win_g0010c00403_02.webp',
    'win_g0010c01700_01.webp',
    'win_g0010c01700_03.webp',
    'win_g0010c01901_03.webp',
    'win_g0240c00100_01.webp',
    'win_g0240c00100_02.webp',
    'win_g0240c00100_03.webp',
    'win_g0240c00200_01.webp',
    'win_g0240c00200_02.webp',
    'win_g0240c00200_03.webp',
    'win_g0240c00300_01.webp',
    'win_g0240c00300_02.webp',
    'win_g0240c00300_03.webp',
    'win_g0240c00400_01.webp',
    'win_g0240c00400_02.webp',
    'win_g0240c00400_03.webp',
    'win_g0240c00500_01.webp',
    'win_g0240c00500_02.webp',
    'win_g0240c00500_03.webp',
    'win_g0290c00100_01.webp',
    'win_g0290c00100_02.webp',
    'win_g0290c00100_03.webp',
    'win_g0290c00101_01.webp',
    'win_g0290c00101_02.webp',
    'win_g0290c00101_03.webp',
    'win_g0290c00200_01.webp',
    'win_g0290c00200_02.webp',
    'win_g0290c00200_03.webp',
    'win_g0290c00201_01.webp',
    'win_g0290c00201_02.webp',
    'win_g0290c00201_03.webp',
    'win_g0290c00300_01.webp',
    'win_g0290c00300_02.webp',
    'win_g0290c00300_03.webp',
    'win_g0290c00400_01.webp',
    'win_g0290c00400_02.webp',
    'win_g0290c00400_03.webp',
    'win_g0290c00500_01.webp',
    'win_g0290c00500_02.webp',
    'win_g0290c00500_03.webp',
    'win_g0290c00600_01.webp',
    'win_g0290c00600_02.webp',
    'win_g0290c00600_03.webp',
    'win_g0290c00601_01.webp',
    'win_g0290c00601_02.webp',
    'win_g0290c00601_03.webp',
    'win_g0290c00602_02.webp',
    'win_g0290c00700_01.webp',
    'win_g0290c00700_02.webp',
    'win_g0290c00700_03.webp',
    'win_g0290c00701_01.webp',
    'win_g0290c00701_02.webp',
    'win_g0290c00701_03.webp',
    'win_g0290c00800_01.webp',
    'win_g0290c00800_02.webp',
    'win_g0290c00800_03.webp',
    'win_g0290c00900_01.webp',
    'win_g0290c00900_02.webp',
    'win_g0290c00900_03.webp',
    'win_g0290c01000_01.webp',
    'win_g0290c01000_02.webp',
    'win_g0290c01000_03.webp',
    'win_g0290c01200_01.webp',
    'win_g0290c01200_02.webp',
    'win_g0290c01200_03.webp',
    'win_g0290c01300_01.webp',
    'win_g0290c01300_02.webp',
    'win_g0290c01300_03.webp',
    'win_g0290c01301_01.webp',
    'win_g0290c01301_02.webp',
    'win_g0290c01301_03.webp',
    'win_g0290c01400_01.webp',
    'win_g0290c01400_02.webp',
    'win_g0290c01400_03.webp',
    'win_g0310c01500_01.webp',
    'win_g0550c00400_01.webp',
    'win_g0800c00203_01.webp',
    'win_g0800c01800_02.webp',
    'win_g0800c01901_01.webp',
    'win_g0800c01901_02.webp',
    'win_g0800c01901_03.webp',
    'win_g0800c02702_01.webp',
    'win_g0800c02702_02.webp',
    'win_g0800c02702_03.webp',
    'win_g0950c00700_02.webp',
    'win_g0950c04000_02.webp',
    'win_g0990c00400_01.webp',
    'win_g0990c00400_02.webp',
    'win_g0990c00400_03.webp',
    'win_g1000c00102_01.webp',
    'win_g1000c00102_02.webp',
    'win_g1000c00102_03.webp',
    'win_g1010c00100_01.webp',
    'win_g1100n00005_01.webp',
    'win_g1100n00005_02.webp',
    'win_g1100n00005_03.webp',
    'win_g1250c00301_03.webp',
    'win_g1250n00011_02.webp',
    'win_g1440c00500_03.webp',
    'win_g1440n00400_01.webp',
    'win_g1440n00400_02.webp',
    'win_g1440n00400_03.webp',
    'win_g1750c00100_01.webp',
    'win_g1750c00100_02.webp',
    'win_g1750c00100_03.webp',
    'win_g1750c00101_01.webp',
    'win_g1750c00101_02.webp',
    'win_g1750c00101_03.webp',
    'win_g1750c00102_01.webp',
    'win_g1750c00102_02.webp',
    'win_g1750c00102_03.webp',
    'win_g1750c00200_01.webp',
    'win_g1750c00200_02.webp',
    'win_g1750c00200_03.webp',
    'win_g1750c00201_01.webp',
    'win_g1750c00201_02.webp',
    'win_g1750c00201_03.webp',
    'win_g1750c00300_01.webp',
    'win_g1750c00300_02.webp',
    'win_g1750c00300_03.webp',
    'win_g1750c00400_01.webp',
    'win_g1750c00400_02.webp',
    'win_g1750c00400_03.webp',
    'win_g1750c00401_01.webp',
    'win_g1750c00401_02.webp',
    'win_g1750c00401_03.webp',
    'win_g1750c00402_01.webp',
    'win_g1750c00402_02.webp',
    'win_g1750c00402_03.webp',
    'win_g1750c00403_02.webp',
    'win_g1750c00403_03.webp',
    'win_g1750c00500_01.webp',
    'win_g1750c00500_02.webp',
    'win_g1750c00500_03.webp',
    'win_g1750c00501_01.webp',
    'win_g1750c00501_02.webp',
    'win_g1750c00501_03.webp',
    'win_g1750c00502_01.webp',
    'win_g1750c00502_02.webp',
    'win_g1750c00502_03.webp',
    'win_g1750c00600_01.webp',
    'win_g1750c00600_02.webp',
    'win_g1750c00600_03.webp',
    'win_g1750c00601_01.webp',
    'win_g1750c00601_02.webp',
    'win_g1750c00601_03.webp',
    'win_g1750c00700_01.webp',
    'win_g1750c00700_02.webp',
    'win_g1750c00700_03.webp',
    'win_g1750c00701_01.webp',
    'win_g1750c00701_02.webp',
    'win_g1750c00701_03.webp',
    'win_g1750c00800_01.webp',
    'win_g1750c00800_02.webp',
    'win_g1750c00800_03.webp',
    'win_g1750c00801_01.webp',
    'win_g1750c00801_02.webp',
    'win_g1750c00801_03.webp',
    'win_g1750c00900_01.webp',
    'win_g1750c00900_02.webp',
    'win_g1750c00900_03.webp',
    'win_g1750c00901_01.webp',
    'win_g1750c00901_02.webp',
    'win_g1750c00901_03.webp',
    'win_g1750c01000_01.webp',
    'win_g1750c01000_02.webp',
    'win_g1750c01000_03.webp',
    'win_g1750c01100_01.webp',
    'win_g1750c01100_02.webp',
    'win_g1750c01100_03.webp',
    'win_g1750c01101_01.webp',
    'win_g1750c01101_02.webp',
    'win_g1750c01101_03.webp',
    'win_g1750c01200_01.webp',
    'win_g1750c01200_02.webp',
    'win_g1750c01200_03.webp',
    'win_g1750c01300_01.webp',
    'win_g1750c01300_02.webp',
    'win_g1750c01300_03.webp',
    'win_g1750c01400_01.webp',
    'win_g1750c01400_02.webp',
    'win_g1750c01400_03.webp',
    'win_g1750c01500_01.webp',
    'win_g1750c01500_02.webp',
    'win_g1750c01500_03.webp',
    'win_g1750c01600_01.webp',
    'win_g1750c01600_02.webp',
    'win_g1750c01600_03.webp',
    'win_g1750c01700_01.webp',
    'win_g1750c01700_02.webp',
    'win_g1750c01700_03.webp',
    'win_g1750c01800_01.webp',
    'win_g1750c01800_02.webp',
    'win_g1750c01800_03.webp',
    'win_g1750c01900_01.webp',
    'win_g1750c01900_02.webp',
    'win_g1750c01900_03.webp',
    'win_g1750c01901_01.webp',
    'win_g1750c01901_02.webp',
    'win_g1750c01901_03.webp',
    'win_g1750c02000_01.webp',
    'win_g1750c02000_02.webp',
    'win_g1750c02000_03.webp',
    'win_g1750c02100_01.webp',
    'win_g1750c02100_02.webp',
    'win_g1750c02100_03.webp',
    'win_g1750c02200_01.webp',
    'win_g1750c02200_02.webp',
    'win_g1750c02200_03.webp',
    'win_g1750c02300_01.webp',
    'win_g1750c02300_02.webp',
    'win_g1750c02300_03.webp',
    'win_g1750c02400_01.webp',
    'win_g1750c02400_02.webp',
    'win_g1750c02400_03.webp',
    'win_g1750c02500_01.webp',
    'win_g1750c02500_02.webp',
    'win_g1750c02500_03.webp',
    'win_g1750c02600_01.webp',
    'win_g1750c02600_02.webp',
    'win_g1750c02600_03.webp',
    'win_g1750c02700_01.webp',
    'win_g1750c02700_02.webp',
    'win_g1750c02700_03.webp',
    'win_g1750c02800_01.webp',
    'win_g1750c02800_02.webp',
    'win_g1750c02800_03.webp',
    'win_g1750c02900_01.webp',
    'win_g1750c02900_02.webp',
    'win_g1750c02900_03.webp',
    'win_g1750c03000_01.webp',
    'win_g1750c03000_02.webp',
    'win_g1750c03000_03.webp',
    'win_g1750c03100_01.webp',
    'win_g1750c03100_02.webp',
    'win_g1750c03200_01.webp',
    'win_g1750c03200_02.webp',
    'win_g1750c03200_03.webp',
    'win_g1750c03300_02.webp',
    'win_g1750c03400_01.webp',
    'win_g1750c03400_02.webp',
    'win_g1750c03400_03.webp',
    'win_g1750c03401_01.webp',
    'win_g1750c03401_02.webp',
    'win_g1750c03401_03.webp',
    'win_g1750c03500_01.webp',
    'win_g1750c03600_01.webp',
    'win_g1750c03600_02.webp',
    'win_g1750c03700_01.webp',
    'win_g1750c03700_02.webp',
    'win_g1750c03800_01.webp',
    'win_g1750c03800_02.webp',
    'win_g1750c03900_01.webp',
    'win_g1750c04000_01.webp',
    'win_g1750c04000_02.webp',
    'win_g1750c04001_01.webp',
    'win_g1750c04001_03.webp',
    'win_g1750n00100_01.webp',
    'win_g1750n00100_02.webp',
    'win_g1750n00200_01.webp',
    'win_g1750n00200_03.webp',
    'win_g1750n00300_01.webp',
    'win_g1750n00700_01.webp',
    'win_g1750n00700_02.webp',
    'win_g2000c00100_03.webp',
    'win_g2000c00700_01.webp',
    'win_g2100n00400_01.webp',
    'win_g2170c00100_01.webp',
    'win_g2170c00100_02.webp',
    'win_g2170c00100_03.webp',
    'win_g2170c00100_08.webp',
    'win_g2170c00101_01.webp',
    'win_g2170c00101_02.webp',
    'win_g2170c00101_03.webp',
    'win_g2170c00101_08.webp',
    'win_g2170c00201_01.webp',
    'win_g2170c00201_02.webp',
    'win_g2170c00201_03.webp',
    'win_g2170c00400_01.webp',
    'win_g2170c00400_02.webp',
    'win_g2170c00400_03.webp',
    'win_g2170c00401_01.webp',
    'win_g2170c00401_02.webp',
    'win_g2170c00401_03.webp',
    'win_g2170c00500_01.webp',
    'win_g2170c00500_02.webp',
    'win_g2170c00500_03.webp',
    'win_g2170c00600_01.webp',
    'win_g2170c00600_02.webp',
    'win_g2170c00600_03.webp',
    'win_g2170c00601_01.webp',
    'win_g2170c00601_02.webp',
    'win_g2170c00601_03.webp',
    'win_g2170c00700_01.webp',
    'win_g2170c00700_02.webp',
    'win_g2170c00700_03.webp',
    'win_g2170c00701_01.webp',
    'win_g2170c00701_02.webp',
    'win_g2170c00701_03.webp',
    'win_g2170c00800_01.webp',
    'win_g2170c00800_02.webp',
    'win_g2170c00800_03.webp',
    'win_g2170c00900_01.webp',
    'win_g2170c00900_02.webp',
    'win_g2170c00900_03.webp',
    'win_g2170c00901_01.webp',
    'win_g2170c00901_02.webp',
    'win_g2170c00901_03.webp',
    'win_g2170c01000_01.webp',
    'win_g2170c01000_02.webp',
    'win_g2170c01000_03.webp',
    'win_g2170n00100_01.webp',
    'win_g2170n00100_02.webp',
    'win_g2170n00100_03.webp',
    'win_g2170n00200_01.webp',
    'win_g2170n00200_02.webp',
    'win_g2170n00200_03.webp',
    'win_g2170n00300_01.webp',
    'win_g2170n00300_02.webp',
    'win_g2170n00300_03.webp',
    'win_g2170n00400_01.webp',
    'win_g2170n00400_02.webp',
    'win_g2170n00400_03.webp',
    'win_g2170n00500_01.webp',
    'win_g2170n00500_02.webp',
    'win_g2170n00500_03.webp',
    'win_g2170n00600_01.webp',
    'win_g2170n00600_02.webp',
    'win_g2170n00600_03.webp',
    'win_g2170n00600_08.webp',
    'win_g2170n00700_01.webp',
    'win_g2170n00700_02.webp',
    'win_g2170n00700_03.webp',
    'win_g2170n00800_01.webp',
    'win_g2170n00800_02.webp',
    'win_g2170n00800_03.webp',
    'win_g3000c00802_01.webp',
    'win_g3000c01802_01.webp',
    'win_g3000c01802_02.webp',
    'win_g3000c01802_03.webp',
    'win_g3000c01901_05.webp',
    'win_g3050c01400_01.webp',
    'win_g3060c00100_01.webp',
    'win_g3060c00100_03.webp',
    'win_g3300c00107_01.webp',
    'win_g3300c00107_02.webp',
    'win_g3300c00107_03.webp',
    'win_g3300c00402_01.webp',
    'win_g3300c00402_02.webp',
    'win_g3300c00402_03.webp',
    'win_g3500c00500_01.webp',
    'win_g3500c00500_02.webp',
    'win_g3500c00500_03.webp',
    'win_g3500c00500_08.webp',
    'win_g3700c00203_01.webp',
    'win_g3700c00203_02.webp',
    'win_g3700c00203_03.webp',
    'win_g3700c01001_03.webp',
    'win_g3700c01200_01.webp',
    'win_g3700c01200_02.webp',
    'win_g3700c01300_02.webp',
    'win_g3700c01800_02.webp',
    'win_g3700c03503_01.webp',
    'win_g3700c03602_01.webp',
    'win_g3700c03602_02.webp',
    'win_g3700c03602_03.webp',
    'win_g3700c06200_01.webp',
    'win_g3700c06200_02.webp',
    'win_g3700c06200_03.webp',
    'win_g3700n00015_01.webp',
    'win_g3760c00100_01.webp',
    'win_g3760c00100_02.webp',
    'win_g3760c00100_03.webp',
    'win_g3760c00100_04.webp',
    'win_g3760c00100_08.webp',
    'win_g3760c00100_09.webp',
    'win_g3760c00101_01.webp',
    'win_g3760c00101_02.webp',
    'win_g3760c00101_03.webp',
    'win_g3760c00101_08.webp',
    'win_g3760c00102_01.webp',
    'win_g3760c00102_02.webp',
    'win_g3760c00102_03.webp',
    'win_g3760c00102_04.webp',
    'win_g3760c00102_08.webp',
    'win_g3760c00103_01.webp',
    'win_g3760c00103_02.webp',
    'win_g3760c00103_03.webp',
    'win_g3760c00104_02.webp',
    'win_g3760c00200_01.webp',
    'win_g3760c00200_02.webp',
    'win_g3760c00200_03.webp',
    'win_g3760c00200_04.webp',
    'win_g3760c00200_08.webp',
    'win_g3760c00300_01.webp',
    'win_g3760c00300_02.webp',
    'win_g3760c00300_03.webp',
    'win_g3760c00301_01.webp',
    'win_g3760c00301_02.webp',
    'win_g3760c00301_03.webp',
    'win_g3760c00301_07.webp',
    'win_g3760c00400_01.webp',
    'win_g3760c00400_02.webp',
    'win_g3760c00400_03.webp',
    'win_g3760c00400_04.webp',
    'win_g3760c00400_05.webp',
    'win_g3760c00400_07.webp',
    'win_g3760c00400_08.webp',
    'win_g3760c00400_09.webp',
    'win_g3760c00400_10.webp',
    'win_g3760c00500_01.webp',
    'win_g3760c00500_02.webp',
    'win_g3760c00500_03.webp',
    'win_g3760c00600_01.webp',
    'win_g3760c00600_02.webp',
    'win_g3760c00600_03.webp',
    'win_g3760c00700_01.webp',
    'win_g3760c00700_02.webp',
    'win_g3760c00700_03.webp',
    'win_g3760c00800_01.webp',
    'win_g3760c00800_02.webp',
    'win_g3760c00800_03.webp',
    'win_g3760c00800_05.webp',
    'win_g3760c00800_07.webp',
    'win_g3760c00900_01.webp',
    'win_g3760c00900_02.webp',
    'win_g3760c00900_03.webp',
    'win_g3760c01000_01.webp',
    'win_g3760c01000_02.webp',
    'win_g3760c01000_03.webp',
    'win_g3760c01000_05.webp',
    'win_g3760c01000_07.webp',
    'win_g3760c01100_01.webp',
    'win_g3760c01100_02.webp',
    'win_g3760c01100_03.webp',
    'win_g3760c01101_01.webp',
    'win_g3760c01101_02.webp',
    'win_g3760c01101_03.webp',
    'win_g3760c01200_01.webp',
    'win_g3760c01200_02.webp',
    'win_g3760c01200_03.webp',
    'win_g3760c01300_01.webp',
    'win_g3760c01300_02.webp',
    'win_g3760c01300_03.webp',
    'win_g3760c01400_01.webp',
    'win_g3760c01400_02.webp',
    'win_g3760c01400_03.webp',
    'win_g4200c00100_01.webp',
    'win_g4200c00100_02.webp',
    'win_g4200c00100_03.webp',
    'win_g4200c00101_01.webp',
    'win_g4200c00101_02.webp',
    'win_g4200c00101_03.webp',
    'win_g4200c00102_01.webp',
    'win_g4200c00102_02.webp',
    'win_g4200c00102_03.webp',
    'win_g4200c00103_01.webp',
    'win_g4200c00103_02.webp',
    'win_g4200c00103_03.webp',
    'win_g4200c00104_01.webp',
    'win_g4200c00104_02.webp',
    'win_g4200c00104_03.webp',
    'win_g4200c00200_01.webp',
    'win_g4200c00200_02.webp',
    'win_g4200c00200_03.webp',
    'win_g4200c00201_01.webp',
    'win_g4200c00201_02.webp',
    'win_g4200c00201_03.webp',
    'win_g4200c00202_01.webp',
    'win_g4200c00202_02.webp',
    'win_g4200c00202_03.webp',
    'win_g4200c00300_01.webp',
    'win_g4200c00300_02.webp',
    'win_g4200c00300_03.webp',
    'win_g4200c00301_01.webp',
    'win_g4200c00301_02.webp',
    'win_g4200c00301_03.webp',
    'win_g4200c00500_01.webp',
    'win_g4200c00500_02.webp',
    'win_g4200c00500_03.webp',
    'win_g4200c00503_01.webp',
    'win_g4200c00503_02.webp',
    'win_g4200c00503_03.webp',
    'win_g4200c00504_01.webp',
    'win_g4200c00504_02.webp',
    'win_g4200c00504_03.webp',
    'win_g4200c00600_01.webp',
    'win_g4200c00600_02.webp',
    'win_g4200c00600_03.webp',
    'win_g4200c00701_01.webp',
    'win_g4200c00701_02.webp',
    'win_g4200c00701_03.webp',
    'win_g4200c00702_01.webp',
    'win_g4200c00702_02.webp',
    'win_g4200c00702_03.webp',
    'win_g4200c00800_01.webp',
    'win_g4200c00800_02.webp',
    'win_g4200c00800_03.webp',
    'win_g4200c00801_01.webp',
    'win_g4200c00801_02.webp',
    'win_g4200c00801_03.webp',
    'win_g4200c00900_01.webp',
    'win_g4200c00900_02.webp',
    'win_g4200c00900_03.webp',
    'win_g4200c01100_02.webp',
    'win_g4200c01200_02.webp',
    'win_g4200c01400_01.webp',
    'win_g4200c01400_02.webp',
    'win_g4200c01400_03.webp',
    'win_g4200c01401_01.webp',
    'win_g4200c01401_02.webp',
    'win_g4200c01401_03.webp',
    'win_g4200c01501_01.webp',
    'win_g4200c01501_02.webp',
    'win_g4200c01501_03.webp',
    'win_g4200c01900_01.webp',
    'win_g4200c01900_02.webp',
    'win_g4200c01900_03.webp',
    'win_g4200c01901_01.webp',
    'win_g4200c01901_02.webp',
    'win_g4200c01901_03.webp',
    'win_g4200c01901_08.webp',
    'win_g4200c01902_01.webp',
    'win_g4200c01902_02.webp',
    'win_g4200c01902_03.webp',
    'win_g4200c02002_01.webp',
    'win_g4200c02002_02.webp',
    'win_g4200c02002_03.webp',
    'win_g4200c02101_01.webp',
    'win_g4200c02101_02.webp',
    'win_g4200c02101_03.webp',
    'win_g4200c02102_01.webp',
    'win_g4200c02102_02.webp',
    'win_g4200c02102_03.webp',
    'win_g4200c02200_01.webp',
    'win_g4200c02200_02.webp',
    'win_g4200c02200_03.webp',
    'win_g4200c02201_01.webp',
    'win_g4200c02201_02.webp',
    'win_g4200c02201_03.webp',
    'win_g4200c02300_01.webp',
    'win_g4200c02300_02.webp',
    'win_g4200c02300_03.webp',
    'win_g4200c02600_01.webp',
    'win_g4200c02600_02.webp',
    'win_g4200c02600_03.webp',
    'win_g4200c02601_01.webp',
    'win_g4200c02601_02.webp',
    'win_g4200c02601_03.webp',
    'win_g4200c02700_01.webp',
    'win_g4200c02700_02.webp',
    'win_g4200c02700_03.webp',
    'win_g4200c02900_01.webp',
    'win_g4200c02900_02.webp',
    'win_g4200c02900_03.webp',
    'win_g4200c03700_01.webp',
    'win_g4200c03700_02.webp',
    'win_g4200c03700_03.webp',
    'win_g4200c03800_01.webp',
    'win_g4200c03800_02.webp',
    'win_g4200c03800_03.webp',
    'win_g4200c03900_01.webp',
    'win_g4200c03900_02.webp',
    'win_g4200c03900_03.webp',
    'win_g4200c04000_01.webp',
    'win_g4200c04000_02.webp',
    'win_g4200c04000_03.webp',
    'win_g4200c04100_01.webp',
    'win_g4200c04100_02.webp',
    'win_g4200c04100_03.webp',
    'win_g4200n00100_01.webp',
    'win_g4200n00100_02.webp',
    'win_g4200n00100_03.webp',
    'win_g4200n00200_01.webp',
    'win_g4200n00200_02.webp',
    'win_g4200n00200_03.webp',
    'win_g4200n00300_01.webp',
    'win_g4200n00300_02.webp',
    'win_g4200n00300_03.webp',
    'win_g4200n00400_01.webp',
    'win_g4200n00400_02.webp',
    'win_g4200n00400_03.webp',
    'win_g4200n00500_01.webp',
    'win_g4200n00500_02.webp',
    'win_g4200n00500_03.webp',
    'win_g5010c03000_03.webp',
    'win_g5100c00100_01.webp',
    'win_g5100c00100_02.webp',
    'win_g5100c00100_03.webp',
    'win_g7000c00200_01.webp',
    'win_g7050c00101_01.webp',
    'win_g7050c00900_01.webp',
    'win_g7050c02000_01.webp',
    'win_g7050c02100_01.webp',
    'win_g7050c02200_01.webp',
    'win_g7050c02300_01.webp',
    'win_g7050c02400_01.webp',
    'win_g7050c02500_01.webp',
    'win_g7050c02600_01.webp',
    'win_g7050c02700_01.webp',
    'win_g7050c02800_01.webp',
    'win_g7050c02900_01.webp',
    'win_g7050c03100_01.webp',
    'win_g7050c03200_01.webp',
    'win_g7050c03300_01.webp',
    'win_g7050c03400_01.webp',
    'win_g7050c03500_01.webp',
    'win_g7050c03600_01.webp',
    'win_g7050c03700_01.webp',
    'win_g7050c03800_01.webp',
    'win_g7050c03900_01.webp',
    'win_g7050c04000_01.webp',
    'win_g7050c04100_01.webp',
    'win_g7050c04300_01.webp',
    'win_g7050n00001_01.webp',
    'win_g7050n00004_01.webp',
    'win_g7300c00100_01.webp',
    'win_g7950c00101_01.webp',
    'win_g7950c00101_02.webp',
    'win_g7950c00101_03.webp',
    'win_g8500c01501_01.webp',
    'win_g8500c03600_01.webp',
    'win_g8500c03900_01.webp',
    'win_g8500n00100_02.webp',
    'win_g8500n00200_01.webp',
    'win_g8500n00300_01.webp',
    'win_g8500n00400_01.webp',
    'win_g8500n00700_01.webp',
  ];
  var PROMO_TEXT_FALLBACK =
    'Thank you for visiting! \uD83D\uDC99\nIf you enjoy our site, please support us on Ko-fi to help keep it free. In return, you\u2019ll receive exclusive sneak peeks and bonus content.';
  var PROMO_NOTICE_LINE_FALLBACK =
    'New exclusive sneak peeks are live right now \u2014 get an early look at what\u2019s coming before everyone else. Don\u2019t miss out!';

  var PERK_PHRASE_KEYS = [
    { key: 'kofi_promo_kw_sneak', fb: 'exclusive sneak peeks' },
    { key: 'kofi_promo_kw_bonus', fb: 'bonus content' },
  ];

  function getPerkPhrases() {
    return PERK_PHRASE_KEYS.map(function (item) {
      return promoT(item.key, item.fb);
    }).filter(function (p) {
      return p && String(p).trim();
    });
  }

  function escRegex(str) {
    return String(str || '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  var _shown = false;
  var _snoozedUntil = 0;
  var _showTimer = null;
  var _resizeTimer = null;

  function promoImgUrl(path) {
    if (typeof global.imgUrl === 'function') return global.imgUrl(path);
    var p = String(path || '');
    if (!p.startsWith('/static/images/')) return p;
    var cdn = global.__GGEN_IMAGE_CDN__;
    if (cdn) {
      return cdn + p.replace(/^\/static\/images/, '/images').replace(/\.(png|jpe?g)$/i, '.webp');
    }
    return p;
  }

  function pickPromoPortraitPath() {
    var featuredSet = Object.create(null);
    PROMO_POPUP_FEATURED_FILES.forEach(function (name) {
      featuredSet[name] = true;
    });
    var toPopupPath = function (name) {
      return '/static/images/Popup/' + name;
    };
    var featured = PROMO_POPUP_FEATURED_FILES.filter(function (name) {
      return PROMO_POPUP_FILES.indexOf(name) !== -1;
    }).map(toPopupPath);
    var rest = PROMO_POPUP_FILES.filter(function (name) {
      return !featuredSet[name];
    }).map(toPopupPath);
    rest.push(MARIA_IMG);
    var useFeatured = featured.length > 0 && Math.random() < PROMO_POPUP_FEATURED_WEIGHT;
    var pool = useFeatured ? featured : rest;
    if (!pool.length) pool = featured.length ? featured : [MARIA_IMG];
    return pool[Math.floor(Math.random() * pool.length)] || MARIA_IMG;
  }

  function applyPromoPortrait() {
    var img = document.querySelector('#kofiDonatePromo .kofi-donate-promo-maria');
    if (!img) return;
    var path = pickPromoPortraitPath();
    var src = promoImgUrl(path);
    if (!src) return;
    var onSized = function () {
      requestAnimationFrame(positionPromo);
    };
    img.onload = onSized;
    img.src = src;
    if (img.complete && img.naturalWidth) onSized();
    img.onerror = function () {
      if (typeof global.gameImageUrlFallback === 'function') {
        global.gameImageUrlFallback(img);
        onSized();
        return;
      }
      img.onerror = null;
      var fb = promoImgUrl(MARIA_IMG);
      if (fb) img.src = fb;
    };
  }

  function promoT(key, fallback) {
    try {
      if (typeof global.t === 'function') {
        var v = global.t(key);
        if (v && v !== key) return v;
      }
    } catch (_) {}
    return fallback;
  }

  function clearLegacyStorage() {
    try {
      LEGACY_KEYS.forEach(function (key) {
        global.localStorage.removeItem(key);
        global.sessionStorage.removeItem(key);
      });
    } catch (_) {}
  }

  function forceShowFromQuery() {
    try {
      return new URLSearchParams(global.location.search).get('kofi_promo') === '1';
    } catch (_) {
      return false;
    }
  }

  function isSnoozed() {
    if (forceShowFromQuery()) return false;
    return _snoozedUntil > global.Date.now();
  }

  function snoozePromo() {
    _snoozedUntil = global.Date.now() + KOFI_PROMO_SNOOZE_MS;
    cancelShowTimer();
  }

  function cancelShowTimer() {
    if (_showTimer) {
      global.clearTimeout(_showTimer);
      _showTimer = null;
    }
  }

  function getPromoText() {
    return promoT('kofi_donate_promo_text', PROMO_TEXT_FALLBACK);
  }

  function getPromoNoticeLine() {
    return promoT('kofi_promo_notice_line', PROMO_NOTICE_LINE_FALLBACK);
  }

  function isKofiNoticeEnabled() {
    try {
      if (global.GgenContentNotices && typeof global.GgenContentNotices.isKofiNoticeEnabled === 'function') {
        return global.GgenContentNotices.isKofiNoticeEnabled();
      }
    } catch (_) {}
    return false;
  }

  async function ensureKofiNoticeStatus() {
    try {
      if (global.GgenContentNotices && typeof global.GgenContentNotices.bootstrapKofiNotice === 'function') {
        await global.GgenContentNotices.bootstrapKofiNotice();
      }
    } catch (_) {}
  }

  function getPromoLines() {
    var lines = splitPromoLines(getPromoText());
    if (isKofiNoticeEnabled()) {
      var noticeLine = String(getPromoNoticeLine() || '').trim();
      if (noticeLine) lines.push(noticeLine);
    }
    return lines;
  }

  function getPromoAriaLabel(lines) {
    return (lines || getPromoLines()).join(' ');
  }

  function splitPromoLines(text) {
    var t = String(text || '').trim();
    if (!t) return [''];
    if (t.indexOf('\n') >= 0) {
      return t.split(/\n+/).map(function (line) { return line.trim(); }).filter(Boolean);
    }
    var m = t.match(/^(.+?[.!?！？。])\s*(.+)$/s);
    if (m) return [m[1], m[2]];
    return [t];
  }

  function isPerksLine(line) {
    var s = String(line || '').toLowerCase();
    return getPerkPhrases().some(function (p) {
      return s.indexOf(String(p).toLowerCase()) >= 0;
    });
  }

  function wrapPerkKeywords(text) {
    var s = String(text || '');
    if (!s) return '';
    var hits = [];
    getPerkPhrases().forEach(function (phrase) {
      var re = new RegExp(escRegex(phrase), 'gi');
      var m;
      while ((m = re.exec(s)) !== null) {
        hits.push({ start: m.index, end: m.index + m[0].length, text: m[0] });
      }
    });
    if (!hits.length) return escHtml(s);
    hits.sort(function (a, b) { return a.start - b.start; });
    var merged = [];
    hits.forEach(function (h) {
      var last = merged[merged.length - 1];
      if (last && h.start < last.end) return;
      merged.push(h);
    });
    var out = '';
    var pos = 0;
    merged.forEach(function (h, i) {
      out += escHtml(s.slice(pos, h.start));
      out += '<span class="kofi-promo-kw">' + escHtml(h.text) + '</span>';
      pos = h.end;
    });
    out += escHtml(s.slice(pos));
    return out;
  }

  function escHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function appendSlotLine(parent, lineHtmlOrText, delay, asHtml, extraClass) {
    var lineEl = document.createElement('span');
    lineEl.className = 'kofi-promo-slot-line' + (extraClass ? ' ' + extraClass : '');
    lineEl.style.setProperty('--kofi-slot-delay', delay + 's');
    var inner = document.createElement('span');
    inner.className = 'kofi-promo-slot-inner';
    if (asHtml) inner.innerHTML = lineHtmlOrText;
    else inner.textContent = lineHtmlOrText;
    lineEl.appendChild(inner);
    parent.appendChild(lineEl);
  }

  function renderSlotText(restart) {
    var root = document.getElementById('kofiDonatePromo');
    var textEl = document.getElementById('kofiDonatePromoText');
    if (!textEl) return;

    var lines = getPromoLines();
    textEl.textContent = '';
    textEl.setAttribute('aria-label', getPromoAriaLabel(lines));
    if (root) {
      root.classList.toggle('has-notice-line', lines.length > 2);
    }

    lines.forEach(function (line, i) {
      var delay = 0.58 + i * 0.26;
      var extraClass = i >= 2 ? 'kofi-promo-slot-line--notice' : '';
      if (isPerksLine(line)) {
        appendSlotLine(textEl, wrapPerkKeywords(line), delay, true, extraClass);
      } else {
        appendSlotLine(textEl, line, delay, false, extraClass);
      }
    });

    if (root) {
      root.classList.remove('is-text-ready');
      if (restart !== false && root.classList.contains('is-visible')) {
        requestAnimationFrame(function () {
          requestAnimationFrame(function () {
            if (root.classList.contains('is-visible')) root.classList.add('is-text-ready');
          });
        });
      }
    }
  }

  function startSlotTextAnimation() {
    var root = document.getElementById('kofiDonatePromo');
    if (!root || !root.classList.contains('is-visible')) return;
    root.classList.remove('is-text-ready', 'is-text-fallback');
    void root.offsetHeight;
    requestAnimationFrame(function () {
      if (!root.classList.contains('is-visible')) return;
      root.classList.add('is-text-ready');
      global.setTimeout(function () {
        if (root.classList.contains('is-visible')) root.classList.add('is-text-fallback');
      }, 1600);
    });
  }

  function isPanelEnterAnimation(name) {
    return name === 'kofi-promo-panel-enter' || name === 'kofi-promo-panel-enter-touch';
  }

  function onPanelAnimationEnd(ev) {
    var name = ev.animationName || ev.webkitAnimationName || '';
    if (isPanelEnterAnimation(name)) clearEnteringState();
  }

  function getEls() {
    return {
      root: document.getElementById('kofiDonatePromo'),
      panel: document.querySelector('#kofiDonatePromo .kofi-donate-promo-panel'),
      target: document.getElementById('kofiHeaderLink'),
    };
  }

  function isMobilePromoDock() {
    return !!(global.matchMedia && global.matchMedia('(max-width:768px)').matches);
  }

  function positionPromo() {
    var els = getEls();
    if (!els.root || !els.panel || !els.target || !els.root.classList.contains('is-visible')) return;

    var tr = els.target.getBoundingClientRect();
    if (!tr.width || !tr.height) return;

    /* Phones: dock + slide up from the bottom (header-anchored placement eats vertical space). */
    if (isMobilePromoDock()) {
      els.root.classList.add('kofi-donate-promo--from-bottom');
      els.root.style.left = '';
      els.root.style.top = '';
      els.root.style.right = '';
      els.root.style.bottom = '';
      els.root.style.transform = '';
      els.panel.style.setProperty('--kofi-promo-origin-x', '50%');
      els.panel.style.setProperty('--kofi-promo-origin-y', '100%');
      setTargetHighlight(true);
      return;
    }

    els.root.classList.remove('kofi-donate-promo--from-bottom');

    var bubble = els.root.querySelector('.kofi-donate-promo-bubble');
    if (!bubble) return;

    var gap = 10;
    var top = tr.bottom + gap + 8;
    var panelH = els.panel.offsetHeight || 140;
    if (top + panelH > global.innerHeight - 12) {
      top = Math.max(tr.top - panelH - gap - 8, 72);
    }

    els.root.style.left = '0px';
    els.root.style.top = Math.round(top) + 'px';

    var br = bubble.getBoundingClientRect();
    var adjust = tr.right - br.right;
    var left = (els.root.offsetLeft || 0) + adjust;
    var rootW = els.root.offsetWidth || els.panel.offsetWidth || 360;
    left = Math.max(12, Math.min(left, global.innerWidth - rootW - 12));
    els.root.style.left = Math.round(left) + 'px';

    br = bubble.getBoundingClientRect();
    adjust = tr.right - br.right;
    if (Math.abs(adjust) > 0.5) {
      left += adjust;
      left = Math.max(12, Math.min(left, global.innerWidth - rootW - 12));
      els.root.style.left = Math.round(left) + 'px';
    }

    var panelW = els.panel.offsetWidth || 360;
    var targetCx = tr.left + tr.width * 0.5;
    var targetCy = tr.top + tr.height * 0.5;
    var rootRect = els.root.getBoundingClientRect();
    var originX = ((targetCx - rootRect.left) / panelW) * 100;
    var originY = ((targetCy - rootRect.top) / panelH) * 100;
    originX = Math.max(8, Math.min(originX, 92));
    originY = Math.max(0, Math.min(originY, 35));
    els.panel.style.setProperty('--kofi-promo-origin-x', originX.toFixed(1) + '%');
    els.panel.style.setProperty('--kofi-promo-origin-y', originY.toFixed(1) + '%');
    setTargetHighlight(true);
  }

  function clearEnteringState() {
    var root = document.getElementById('kofiDonatePromo');
    if (root) root.classList.remove('is-entering');
  }

  function setTargetHighlight(on) {
    var target = document.getElementById('kofiHeaderLink');
    if (target) target.classList.toggle('kofi-donate-promo-target-highlight', !!on);
  }

  function closeKofiDonatePromo(snooze) {
    var els = getEls();
    if (!els.root || !els.root.classList.contains('is-visible')) return;
    els.root.classList.remove('is-visible', 'is-entering', 'is-text-ready', 'is-text-fallback', 'kofi-donate-promo--from-bottom');
    els.root.setAttribute('aria-hidden', 'true');
    els.root.hidden = true;
    setTargetHighlight(false);
    var panel = els.root.querySelector('.kofi-donate-promo-panel');
    if (panel) panel.classList.remove('is-close-visible');
    if (snooze !== false) snoozePromo();
  }

  function openKofiDonatePromo() {
    if (_shown || isSnoozed()) return;

    var els = getEls();
    if (!els.root || !els.panel || !els.target) return;

    applyPromoPortrait();

    renderSlotText(false);

    _shown = true;
    cancelShowTimer();
    els.root.hidden = false;
    if (isMobilePromoDock()) els.root.classList.add('kofi-donate-promo--from-bottom');
    else els.root.classList.remove('kofi-donate-promo--from-bottom');
    els.root.classList.add('is-visible', 'is-entering');
    els.root.setAttribute('aria-hidden', 'false');
    startSlotTextAnimation();
    requestAnimationFrame(function () {
      positionPromo();
      requestAnimationFrame(positionPromo);
    });
    global.setTimeout(clearEnteringState, 1050);
    global.setTimeout(positionPromo, 1300);
  }

  async function openKofiDonatePromoAsync() {
    await ensureKofiNoticeStatus();
    openKofiDonatePromo();
  }

  function scheduleShow() {
    if (!document.getElementById('kofiDonatePromo') || !document.getElementById('kofiHeaderLink')) return;
    if (isSnoozed()) return;

    cancelShowTimer();
    var delay = forceShowFromQuery() ? 0 : KOFI_PROMO_DELAY_MS;
    _showTimer = global.setTimeout(function () {
      void openKofiDonatePromoAsync();
    }, delay);
  }

  function bindEvents() {
    var root = document.getElementById('kofiDonatePromo');
    if (!root) return;

    var closeBtn = root.querySelector('.kofi-donate-promo-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        closeKofiDonatePromo(true);
      });
    }

    var panel = root.querySelector('.kofi-donate-promo-panel');
    if (panel) {
      panel.addEventListener('touchstart', function () {
        panel.classList.add('is-close-visible');
      }, { passive: true });
      panel.addEventListener('animationend', onPanelAnimationEnd);
      panel.addEventListener('webkitAnimationEnd', onPanelAnimationEnd);
    }

    var kofiLink = document.getElementById('kofiHeaderLink');
    if (kofiLink) {
      kofiLink.addEventListener('click', function () {
        if (global.GgenContentNotices && typeof global.GgenContentNotices.markKofiPostSeen === 'function') {
          global.GgenContentNotices.markKofiPostSeen();
        }
        snoozePromo();
        if (root.classList.contains('is-visible')) closeKofiDonatePromo(false);
      });
    }


    global.addEventListener('resize', function () {
      clearTimeout(_resizeTimer);
      _resizeTimer = global.setTimeout(positionPromo, 80);
    });
    global.addEventListener('scroll', function () {
      if (!root.classList.contains('is-visible')) return;
      requestAnimationFrame(positionPromo);
    }, { passive: true });

    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && root.classList.contains('is-visible')) closeKofiDonatePromo(true);
    });
  }

  function syncPromoI18n() {
    var closeBtn = document.querySelector('#kofiDonatePromo .kofi-donate-promo-close');
    if (closeBtn) {
      closeBtn.setAttribute('aria-label', promoT('whats_new_close', 'Close'));
    }
    void ensureKofiNoticeStatus().then(function () {
      renderSlotText(false);
      if (document.getElementById('kofiDonatePromo') && document.getElementById('kofiDonatePromo').classList.contains('is-visible')) {
        startSlotTextAnimation();
        requestAnimationFrame(positionPromo);
      }
    });
  }

  function init() {
    clearLegacyStorage();
    bindEvents();
    renderSlotText(false);
    syncPromoI18n();
    scheduleShow();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  global.closeKofiDonatePromo = closeKofiDonatePromo;
  global.openKofiDonatePromo = openKofiDonatePromoAsync;
  global.KofiDonatePromo = {
    close: closeKofiDonatePromo,
    open: openKofiDonatePromoAsync,
    reposition: positionPromo,
    syncI18n: syncPromoI18n,
    refreshNoticeLine: function () {
      renderSlotText(false);
      if (document.getElementById('kofiDonatePromo') && document.getElementById('kofiDonatePromo').classList.contains('is-visible')) {
        startSlotTextAnimation();
        requestAnimationFrame(positionPromo);
      }
    },
  };
})(typeof window !== 'undefined' ? window : globalThis);
