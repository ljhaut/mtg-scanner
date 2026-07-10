import AddPhotoAlternateIcon from "@mui/icons-material/AddPhotoAlternate"
import CheckCircleIcon from "@mui/icons-material/CheckCircle"
import CloudUploadIcon from "@mui/icons-material/CloudUpload"
import { Box, Button, Container, Stack, Typography } from "@mui/material"
import { FC, useEffect, useState } from "react"
import { uploadImage } from "../services/scannerService"

const ImageUpload: FC = () => {
  const [selectedImage, setSelectedImage] = useState<File | null>(null)

  useEffect(() => {
    const handlePaste = (event: ClipboardEvent) => {
      const files = Array.from(event.clipboardData?.files ?? [])
      const image = files.find((file) => file.type.startsWith("image/"))

      if (image) {
        setSelectedImage(image)
      }
    }

    window.addEventListener("paste", handlePaste)

    return () => {
      window.removeEventListener("paste", handlePaste)
    }
  }, [])

  const handleUpload = async () => {
    if (!selectedImage) return

    await uploadImage(selectedImage)
  }

  return (
    <Box
      component="main"
      sx={{
        minHeight: "100vh",
        bgcolor: "background.default",
        display: "flex",
        alignItems: { xs: "flex-start", md: "center" },
        py: { xs: 6, md: 8 },
      }}
    >
      <Container maxWidth="md">
        <Stack spacing={4}>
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
              Upload a card image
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
              Choose an image file to prepare it for scanning by the MTG card
              recognition backend.
            </Typography>
          </Box>

          <Box
            component="section"
            aria-labelledby="upload-title"
            sx={{
              bgcolor: "#fff",
              border: "1px dashed",
              borderColor: selectedImage ? "primary.main" : "divider",
              borderRadius: 2,
              p: { xs: 3, md: 5 },
              textAlign: "center",
            }}
          >
            <Stack spacing={2.5} sx={{ alignItems: "center" }}>
              <Box
                sx={{
                  alignItems: "center",
                  bgcolor: "primary.main",
                  borderRadius: "50%",
                  color: "#fff",
                  display: "flex",
                  height: 64,
                  justifyContent: "center",
                  width: 64,
                }}
              >
                {selectedImage ? (
                  <CheckCircleIcon fontSize="large" />
                ) : (
                  <AddPhotoAlternateIcon fontSize="large" />
                )}
              </Box>

              <Box>
                <Typography id="upload-title" component="h2" variant="h5">
                  {selectedImage ? selectedImage.name : "Select card artwork"}
                </Typography>
                <Typography color="text.secondary" sx={{ mt: 0.75 }}>
                  PNG, JPG, GIF, WebP, and other image formats are accepted. You
                  can also paste an image from your clipboard.
                </Typography>
              </Box>

              <Button
                component="label"
                startIcon={<CloudUploadIcon />}
                variant="contained"
              >
                Choose image
                <input
                  accept="image/*"
                  hidden
                  type="file"
                  onChange={(event) => {
                    setSelectedImage(event.target.files?.[0] ?? null)
                  }}
                />
              </Button>
              <Button
                disabled={!selectedImage}
                onClick={handleUpload}
                variant="outlined"
              >
                Upload image
              </Button>
            </Stack>
          </Box>
        </Stack>
      </Container>
    </Box>
  )
}

export default ImageUpload
