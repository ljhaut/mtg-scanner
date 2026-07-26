import { Alert, Box, Paper, Stack, Typography } from "@mui/material"
import { useState } from "react"
import { ScanResponse } from "../types/scan"
import { CardFinish, PrintingSelection, SelectedCard } from "../types/selection"
import DetectedCardResult from "./DetectedCardResult"
import SelectedCardsTotal from "./SelectedCardsTotal"

type ScanResultsProps = {
  imageUrl: string
  scan: ScanResponse
}

const ScanResults = ({ imageUrl, scan }: ScanResultsProps) => {
  const [selections, setSelections] = useState<Record<number, PrintingSelection>>(() =>
    Object.fromEntries(
      scan.results.flatMap((result) =>
        result.suggested_printing_id ?? result.matches[0]?.id
          ? [
              [
                result.mask_index,
                {
                  candidateId:
                    result.suggested_printing_id ?? result.matches[0].id,
                  finish: "nonfoil",
                },
              ],
            ]
          : [],
      ),
    ),
  )
  const selectedCards: SelectedCard[] = scan.results.flatMap((result) => {
    const selection = selections[result.mask_index]
    const selected = result.matches.find(
      (candidate) => candidate.id === selection?.candidateId,
    )
    return selected ? [{ card: selected, finish: selection.finish }] : []
  })

  const selectCard = (maskIndex: number, candidateId: string) => {
    setSelections((current) => ({
      ...current,
      [maskIndex]: { candidateId, finish: "nonfoil" },
    }))
  }

  const selectFinish = (maskIndex: number, finish: CardFinish) => {
    setSelections((current) => ({
      ...current,
      [maskIndex]: { ...current[maskIndex], finish },
    }))
  }

  return (
  <Stack spacing={3}>
    <Box
      sx={{
        display: "grid",
        gap: 2,
        gridTemplateColumns: {
          xs: "1fr",
          md: "minmax(0, 1fr) 220px",
        },
      }}
    >
      <SelectedCardsTotal cards={selectedCards} />
      <Paper
        variant="outlined"
        sx={{ p: 1.5 }}
      >
        <Typography
          color="text.secondary"
          component="h2"
          variant="caption"
          sx={{ display: "block", fontWeight: 700, mb: 1 }}
        >
          ORIGINAL IMAGE
        </Typography>
        <Box
          alt="Original uploaded card image"
          component="img"
          src={imageUrl}
          sx={{
            borderRadius: 1.5,
            display: "block",
            height: { xs: 180, md: 130 },
            objectFit: "contain",
            width: "100%",
          }}
        />
      </Paper>
    </Box>
    <Stack spacing={2.5} sx={{ minWidth: 0 }}>
      {scan.results.length === 0 ? (
        <Alert severity="info">No cards were detected in this image.</Alert>
      ) : (
        scan.results.map((result, index) => (
          <DetectedCardResult
            finish={selections[result.mask_index]?.finish}
            index={index}
            key={result.mask_index}
            onFinishChange={(finish) =>
              selectFinish(result.mask_index, finish)
            }
            onSelect={(candidateId) =>
              selectCard(result.mask_index, candidateId)
            }
            result={result}
            selectedId={selections[result.mask_index]?.candidateId}
          />
        ))
      )}
    </Stack>
  </Stack>
  )
}

export default ScanResults
