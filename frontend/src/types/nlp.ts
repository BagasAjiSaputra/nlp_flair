export interface CandidateScore {
  word: string;
  source: string;
  in_kbbi: boolean;
  edit_distance: number;
  max_len: number;
  lev_sim: number;
  subseq_ratio: number;
  skeleton_match: number;
  first_char_match: number;
  spelling_score: number;
  lexicon_prior: number;
  forward_log_prob: number;
  backward_log_prob: number;
  forward_prob: number;
  backward_prob: number;
  flair_score: number;
  final_score: number;
  confidence_pct: number;
  is_winner: boolean;
}

export interface TokenAnalysis {
  index: number;
  original: string;
  preprocessed: string;
  normalized: string;
  status: string;
  reason: string;
  changed: boolean;
  consonant_skeleton: string;
  left_context: string;
  right_context: string;
  candidates: CandidateScore[];
}

export interface NormalizationResponse {
  input_text: string;
  preprocessed_text: string;
  normalized_text: string;
  elapsed_ms: number;
  flair_mode: string;
  weights: {
    flair: number;
    spelling: number;
    lexicon: number;
  };
  stats: {
    total_tokens: number;
    baku_count: number;
    normalized_count: number;
  };
  tokens: TokenAnalysis[];
}

export interface BatchSampleItem {
  id: number;
  kategori: string;
  komentar_asli: string;
  target_baku: string;
  sumber: string;
}

export interface BatchResultRow extends BatchSampleItem {
  predicted_baku: string;
  exact_match: boolean;
  token_accuracy: number;
  elapsed_ms: number;
  normalized_tokens_count: number;
}

export interface BatchEvalResponse {
  total_samples: number;
  exact_match_count: number;
  exact_match_rate: number;
  avg_token_accuracy: number;
  total_elapsed_ms: number;
  results: BatchResultRow[];
}

export interface EngineStatus {
  ready: boolean;
  flair_loaded: boolean;
  flair_models: string[];
  device: string;
  lexicon_stats: {
    kbbi_formal_words: number;
    kbbi_cakapan_words: number;
    kbbi_redirects: number;
    slang_lexicon_keys: number;
    skeleton_buckets: number;
  };
}

