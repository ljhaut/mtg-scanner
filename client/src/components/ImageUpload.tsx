import RestartAltIcon from "@mui/icons-material/RestartAlt"
import { Box, Button, Container, Stack, Typography } from "@mui/material"
import axios from "axios"
import { FC, useEffect, useState } from "react"
import { uploadImage } from "../services/scannerService"
import { ScanResponse } from "../types/scan"
import ScanResults from "./ScanResults"
import UploadPanel from "./UploadPanel"

const ImageUpload: FC = () => {
  const [selectedImage, setSelectedImage] = useState<File | null>(null)
  const [imageUrl, setImageUrl] = useState<string | null>(null)
  const [scan, setScan] = useState<ScanResponse | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!selectedImage) {
      setImageUrl(null)
      return
    }

    const url = URL.createObjectURL(selectedImage)
    setImageUrl(url)

    return () => URL.revokeObjectURL(url)
  }, [selectedImage])

  useEffect(() => {
    const handlePaste = (event: ClipboardEvent) => {
      const files = Array.from(event.clipboardData?.files ?? [])
      const image = files.find((file) => file.type.startsWith("image/"))

      if (image) handleImageChange(image)
    }

    window.addEventListener("paste", handlePaste)
    return () => window.removeEventListener("paste", handlePaste)
  }, [])

  const handleImageChange = (image: File | null) => {
    setSelectedImage(image)
    setError(null)
  }

  const handleUpload = async () => {
    if (!selectedImage) return

    setIsUploading(true)
    setError(null)
    try {
      setScan(await uploadImage(selectedImage))
    } catch (uploadError) {
      setError(
        axios.isAxiosError(uploadError)
          ? (uploadError.response?.data?.detail ??
              "The image could not be scanned.")
          : "The image could not be scanned.",
      )
    } finally {
      setIsUploading(false)
    }
  }

  const reset = () => {
    setSelectedImage(null)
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
                  ? `${scan.results.length} card${scan.results.length === 1 ? "" : "s"} detected in ${selectedImage?.name}.`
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

          {scan && imageUrl ? (
            <ScanResults imageUrl={imageUrl} scan={scan} />
          ) : (
            <UploadPanel
              error={error}
              isUploading={isUploading}
              onImageChange={handleImageChange}
              onUpload={handleUpload}
              selectedImage={selectedImage}
            />
          )}
        </Stack>
      </Container>
    </Box>
  )
}

export default ImageUpload
