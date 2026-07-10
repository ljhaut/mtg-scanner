import { CssBaseline, ThemeProvider, createTheme } from "@mui/material"
import ImageUpload from "./components/ImageUpload"

const theme = createTheme({
  palette: {
    background: {
      default: "#f7f7f4",
    },
    primary: {
      main: "#1f4d47",
    },
  },
  shape: {
    borderRadius: 8,
  },
  typography: {
    fontFamily:
      'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  },
})

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <ImageUpload />
    </ThemeProvider>
  )
}

export default App
