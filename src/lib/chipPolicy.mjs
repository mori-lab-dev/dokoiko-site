// 旅先の丸いタグ（reasonChips）のうち、画面と構造化データに出さないもの（2026-12-11・本人の決定）。
// 「ひとり旅向け」「カップル向け」「友達と」は、旅先を作るスクリプトが固定値（situations）から付けたもので、旅先ごとの根拠が無い。
// データ（situations・reasonChips）は消さない。表示だけ止める（この表から外せば戻る）。
export const HIDDEN_CHIPS = ['ひとり旅向け', 'カップル向け', '友達と'];
export const visibleChips = (chips) => (Array.isArray(chips) ? chips : []).filter((c) => !HIDDEN_CHIPS.includes(c));
