import api from "./api"
import { CardCandidate, ScanResponse } from "../types/scan"

type CardSearchResponse = {
  results: CardCandidate[]
}

const normalizeCandidate = (candidate: CardCandidate): CardCandidate => ({
  ...candidate,
  name_score: candidate.name_score ?? candidate.score,
  art_score: candidate.art_score ?? null,
  full_card_score: candidate.full_card_score ?? null,
  visual_score: candidate.visual_score ?? null,
})

export const uploadImage = async (file: File): Promise<ScanResponse> => {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await api.post<ScanResponse>("/image-upload", formData)

  return {
    ...data,
    results: data.results.map((result) => ({
      ...result,
      matches: result.matches.map(normalizeCandidate),
    })),
  }
}

export const searchCardPrintings = async (
  query: string,
): Promise<CardCandidate[]> => {
  const { data } = await api.get<CardSearchResponse>(
    "/cards/printings/search",
    { params: { q: query } },
  )

  return data.results.map(normalizeCandidate)
}
