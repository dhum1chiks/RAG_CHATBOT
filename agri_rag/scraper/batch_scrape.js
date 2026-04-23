const axios = require('axios');
const fs = require('fs');

const SERVER_URL = 'http://localhost:3000/api/scrape';
const OUTPUT_FILE = 'agri_data_vault.json';

const resources = [
    // FAO PDFs
    'https://www.fao.org/3/i8013en/i8013en.pdf',
    'https://www.fao.org/3/i2800e/i2800e.pdf',
    'https://www.fao.org/3/a0443e/a0443e.pdf',
    'https://www.fao.org/3/cb7502en/cb7502en.pdf',
    'https://www.fao.org/3/y5041e/y5041e.pdf',
    
    // GitHub Q&A (Raw Markdown)
    'https://raw.githubusercontent.com/jyothikutti15-jpg/KisanVaani/main/README.md',
    
    // USDA Indexes
    'https://www.ars.usda.gov/research/datasets',
    'https://www.nass.usda.gov/Publications/index.php'
];

async function runBatch() {
    console.log(`🚀 Starting batch scrape of ${resources.length} resources...`);
    const vault = [];

    for (const url of resources) {
        try {
            console.log(`⏳ Scraping: ${url}`);
            const response = await axios.post(SERVER_URL, { url });
            
            if (response.data) {
                vault.push({
                    url,
                    timestamp: new Date().toISOString(),
                    data: response.data
                });
                console.log(`✅ Success: ${response.data.metadata.title}`);
            }
        } catch (e) {
            console.error(`❌ Failed: ${url} (Error: ${e.message})`);
        }
    }

    fs.writeFileSync(OUTPUT_FILE, JSON.stringify(vault, null, 2));
    console.log(`\n\n🎯 COMPLETED!`);
    console.log(`📂 Saved ${vault.length} documents to: ${OUTPUT_FILE}`);
}

runBatch();
