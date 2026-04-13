import { chromium } from "playwright";
import { pathToFileURL } from "url";
import path from "path";
import fs from "fs";

const [, , htmlArg, pdfArg, browserArg] = process.argv;

if (!htmlArg || !pdfArg) {
  console.error("Usage: node tools/print_html_to_pdf.mjs <input.html> <output.pdf> [browserPath]");
  process.exit(1);
}

const htmlPath = path.resolve(htmlArg);
const pdfPath = path.resolve(pdfArg);
const browserPath =
  browserArg ||
  [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
  ].find((candidate) => fs.existsSync(candidate));

if (!browserPath) {
  console.error("No supported browser found. Pass a browser executable path explicitly.");
  process.exit(1);
}

const browser = await chromium.launch({
  executablePath: browserPath,
  headless: true,
});

try {
  const page = await browser.newPage();
  await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle" });
  await page.waitForFunction(() => window.__PDF_READY === true, { timeout: 30000 });
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    margin: {
      top: "14mm",
      right: "12mm",
      bottom: "16mm",
      left: "12mm",
    },
  });
  console.log(`PDF written to ${pdfPath}`);
} finally {
  await browser.close();
}
