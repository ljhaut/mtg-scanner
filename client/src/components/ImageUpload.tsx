import RestartAltIcon from "@mui/icons-material/RestartAlt"
import { Box, Button, Container, Stack, Typography } from "@mui/material"
import axios from "axios"
import { FC, useEffect, useState } from "react"
import { uploadImage } from "../services/scannerService"
import { ScanResponse } from "../types/scan"
import ScanResults from "./ScanResults"
import UploadPanel from "./UploadPanel"

const ImageUpload: FC = () => {
  const [draft, setDraft] = useState<File | null>(null)
  const [scan, setScan] = useState<{ file: File; response: ScanResponse } | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const resultFile = scan?.file ?? null
  const scanResponse = scan?.response ?? null
  const [imageUrl, setImageUrl] = useState<string | null>(null)

  useEffect(() => {
    if (!resultFile) {
      setImageUrl(null)
      return
    }

    const url = URL.createObjectURL(resultFile)
    setImageUrl(url)

    return () => URL.revokeObjectURL(url)
  }, [resultFile])

  useEffect(() => {
    const handlePaste = (event: ClipboardEvent) => {
      if (isUploading || scan) return
      const files = Array.from(event.clipboardData?.files ?? [])
      const image = files.find((file) => file.type.startsWith("image/"))

      if (image) {
        setDraft(image)
        setError(null)
      }
    }

    window.addEventListener("paste", handlePaste)
    return () => window.removeEventListener("paste", handlePaste)
  }, [isUploading, scan])

  const handleImageChange = (image: File | null) => {
    if (isUploading || scan) return
    setDraft(image)
    setError(null)
  }

  const handleUpload = async () => {
    if (!draft || isUploading || scan) return

    setIsUploading(true)
    setError(null)
    try {
      const file = draft
      setScan({ file, response: await uploadImage(file) })
    } catch (uploadError) {
      const detail = axios.isAxiosError(uploadError)
        ? uploadError.response?.data?.detail
        : undefined
      setError(
        typeof detail === "string" ? detail : "The image could not be scanned.",
      )
    } finally {
      setIsUploading(false)
    }
  }

  const reset = () => {
    setDraft(null)
    setScan(null)
    setError(null)
  }

  return (
    <Box
      component="main"
      sx={{
        alignItems: scan ? "flex-start" : { xs: "flex-start", md: "center" },
        bgcolor: "background.default",
        display: "flex",
        minHeight: "100vh",
        py: { xs: 6, md: 8 },
      }}
    >
      <Container maxWidth={scan ? "xl" : "md"}>
        <Stack spacing={4}>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            sx={{ alignItems: { sm: "flex-start" }, justifyContent: "space-between", gap: 3 }}
          >
            <Box>
              <Typography
                component="p"
                sx={{
                  color: "primary.main",
                  fontSize: "0.78rem",
                  fontWeight: 800,
                  letterSpacing: "0.08em",
                  mb: 1,
                  textTransform: "uppercase",
                }}
              >
                MTG Scanner
              </Typography>
              <Typography
                id="page-title"
                component="h1"
                variant="h2"
                sx={{
                  color: "#121417",
                  fontSize: { xs: "2.5rem", md: "4.5rem" },
                  fontWeight: 800,
                  letterSpacing: 0,
                  lineHeight: 1,
                }}
              >
                {scan ? "Your scan results" : "Upload a card image"}
              </Typography>
              <Typography
                sx={{
                  color: "text.secondary",
                  fontSize: { xs: "1rem", md: "1.2rem" },
                  lineHeight: 1.6,
                  maxWidth: 620,
                  mt: 2,
                }}
              >
                {scan
                  ? `${scan.response.results.length} card${scan.response.results.length === 1 ? "" : "s"} detected in ${scan.file.name}.`
                  : "Choose a photo containing one or more cards and we’ll identify the likely printings."}
              </Typography>
            </Box>
            {scan && (
              <Button
                onClick={reset}
                startIcon={<RestartAltIcon />}
                variant="contained"
                sx={{ flexShrink: 0 }}
              >
                Scan another image
              </Button>
            )}
          </Stack>

          {scan && imageUrl && scanResponse ? (
            <ScanResults imageUrl={imageUrl} scan={scanResponse} />
          ) : !scan ? (
            <UploadPanel
              error={error}
              isUploading={isUploading}
              onImageChange={handleImageChange}
              onUpload={handleUpload}
              selectedImage={draft}
            />
          ) : null}
        </Stack>
      </Container>
    </Box>
  )
}

export default ImageUpload
