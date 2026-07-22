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
}

export type ScannedCard = {
  mask_index: number
  card_image: string | null
  text: string
  texts: OcrTextCandidate[]
  matches: CardCandidate[]
}

export type ScanResponse = {
  results: ScannedCard[]
}
