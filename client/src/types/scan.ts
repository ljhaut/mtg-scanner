export type OcrTextCandidate = {
  text: string
  confidence: number
}

export type CardCandidate = {
  id: string
  oracle_id: string | null
  name: string
  set_code: string
  set_name: string
  collector_number: string
  released_at: string | null
  rarity: string
  image_uris: Record<string, string | null> | null
  prices: Record<string, string | null>
  purchase_uris: Record<string, string | null> | null
  score: number
  name_score: number | null
  art_score: number | null
  full_card_score: number | null
  visual_score: number | null
}

export type RecognitionStatus =
  | "confident"
  | "ambiguous"
  | "low_confidence"
  | "visual_index_unavailable"

export type ScannedCard = {
  mask_index: number
  card_image: string | null
  text: string
  texts: OcrTextCandidate[]
  matches: CardCandidate[]
  recognition_status: RecognitionStatus
  recognition_source: "title_and_visual" | "global_visual" | "none"
  suggested_printing_id: string | null
}

export type ScanResponse = {
  results: ScannedCard[]
}
