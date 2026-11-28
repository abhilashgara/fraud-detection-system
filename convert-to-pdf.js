const puppeteer = require('puppeteer');
const path = require('path');
const fs = require('fs');

(async () => {
  try {
    console.log('🚀 Starting PDF conversion...');

    const browser = await puppeteer.launch({
      headless: 'new',
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    const page = await browser.newPage();

    // Set viewport for consistent rendering
    await page.setViewport({ width: 1200, height: 1600 });

    // Path to HTML file
    const htmlPath = path.join(__dirname, 'FRAUD_DETECTION_REPORT_WITH_DIAGRAMS.html');
    const pdfPath = path.join(__dirname, 'FRAUD_DETECTION_SYSTEM_DESIGN_REPORT.pdf');

    console.log(`📄 Loading: ${htmlPath}`);

    // Load the HTML file
    await page.goto(`file://${htmlPath}`, {
      waitUntil: 'networkidle2',
      timeout: 60000
    });

    console.log('⏳ Rendering diagrams...');

    // Wait for mermaid diagrams to render
    await page.waitForFunction(
      () => document.querySelectorAll('svg').length > 0,
      { timeout: 30000 }
    );

    console.log('🎨 Generating PDF...');

    // Generate PDF with optimized settings
    await page.pdf({
      path: pdfPath,
      format: 'A4',
      margin: {
        top: '20mm',
        right: '20mm',
        bottom: '20mm',
        left: '20mm'
      },
      printBackground: true,
      scale: 1.0,
      displayHeaderFooter: false,
      timeout: 60000
    });

    console.log(`✅ PDF created successfully: ${pdfPath}`);

    // Check file size
    const stats = fs.statSync(pdfPath);
    const sizeInMB = (stats.size / 1024 / 1024).toFixed(2);
    console.log(`📊 PDF Size: ${sizeInMB} MB`);

    await browser.close();
    console.log('✨ Conversion complete!');

  } catch (error) {
    console.error('❌ Error during PDF conversion:', error);
    process.exit(1);
  }
})();
