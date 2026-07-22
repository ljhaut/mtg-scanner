import { CardCandidate } from "./scan"

export type CardFinish = "nonfoil" | "foil"

export type PrintingSelection = {
  candidateId: string
  finish: CardFinish
}

export type SelectedCard = {
  card: CardCandidate
  finish: CardFinish
}
