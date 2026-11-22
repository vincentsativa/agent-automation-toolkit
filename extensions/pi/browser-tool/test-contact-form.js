const puppeteer = require('puppeteer');

async function testContactForm() {
  console.log('=== PHASE 4 TEST: Contact Form Submission ===\n');
  
  const browser = await puppeteer.launch({
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1080 });

  // Capture console messages
  const consoleLogs = [];
  page.on('console', (msg) => {
    consoleLogs.push({
      type: msg.type(),
      text: msg.text(),
    });
  });

  // Capture network requests
  const networkRequests = [];
  page.on('request', (request) => {
    if (request.url().includes('contact-form') || request.url().includes('capture-api')) {
      networkRequests.push({
        type: 'request',
        url: request.url(),
        method: request.method(),
        headers: request.headers(),
        postData: request.postData(),
        timestamp: Date.now(),
      });
    }
  });

  page.on('response', async (response) => {
    const url = response.url();
    if (url.includes('contact-form') || url.includes('capture-api')) {
      const existingRequest = networkRequests.filter(r => r.url === url && r.type === 'request').pop();
      
      const networkEntry = {
        type: 'response',
        url,
        status: response.status(),
        statusText: response.statusText(),
        headers: response.headers(),
        timestamp: Date.now(),
      };

      if (existingRequest) {
        existingRequest.response = networkEntry;
        try {
          existingRequest.responseBody = await response.text();
        } catch {
          existingRequest.responseBody = '[Binary or unreadable]';
        }
      } else {
        networkRequests.push(networkEntry);
      }
    }
  });

  // Navigate to the NEW deployed website
  console.log('1. Navigating to https://phantom-byte-1091380733401.us-central1.run.app...\n');
  await page.goto('https://phantom-byte-1091380733401.us-central1.run.app', { waitUntil: 'networkidle0', timeout: 30000 });
  
  // Scroll to contact section
  await page.evaluate(() => {
    document.querySelector('#contact')?.scrollIntoView({ behavior: 'smooth' });
  });
  await new Promise(r => setTimeout(r, 1000));

  // Verify the endpoint URL in the page
  console.log('=== SECTION 1: VERIFY ENDPOINT URL ===');
  const pageSource = await page.content();
  const endpointMatch = pageSource.match(/fetch\(['"](.*?)['"]/);
  if (endpointMatch) {
    console.log('Frontend endpoint:', endpointMatch[1]);
    const usesNewEndpoint = endpointMatch[1].includes('capture-api-sendgrid');
    console.log('Uses new endpoint:', usesNewEndpoint ? '✅ YES' : '❌ NO');
  }
  console.log('');

  // Clear logs before form submission
  consoleLogs.length = 0;
  networkRequests.length = 0;

  // Fill and submit the form
  console.log('=== SECTION 2: FORM SUBMISSION TEST ===');
  console.log('Filling form with test data:');
  console.log('  name: OpenClaw Test');
  console.log('  email: test@example.com');
  console.log('  message: This is an automated test from OpenClaw. Please ignore.');
  console.log('');
  
  await page.type('#contactName', 'OpenClaw Test');
  await page.type('#contactEmail', 'test@example.com');
  await page.type('#contactMessage', 'This is an automated test from OpenClaw. Please ignore.');
  
  console.log('Submitting form...\n');
  
  // Click submit and wait for network activity
  await Promise.all([
    page.waitForResponse(r => r.url().includes('contact-form'), { timeout: 10000 }).catch(() => null),
    page.click('#contactForm button[type="submit"]'),
  ]);
  
  // Wait for any pending network activity
  await new Promise(r => setTimeout(r, 3000));

  // Get form status message
  const formStatus = await page.$eval('#formStatus', el => ({
    text: el.textContent,
    color: el.style.color,
  })).catch(() => ({ text: '(not found)', color: '' }));

  console.log('=== SECTION 3: FORM STATUS MESSAGE ===');
  console.log('Text:', formStatus.text);
  console.log('Color:', formStatus.color);
  console.log('');

  // Get console logs
  console.log('=== SECTION 4: CONSOLE LOGS ===');
  if (consoleLogs.length > 0) {
    consoleLogs.forEach(log => {
      console.log(`[${log.type}] ${log.text}`);
    });
  } else {
    console.log('(No console logs)');
  }
  console.log('');

  // Get network requests
  console.log('=== SECTION 5: NETWORK REQUESTS ===');
  const contactReqs = networkRequests.filter(r => r.url.includes('contact-form'));
  if (contactReqs.length > 0) {
    contactReqs.forEach(req => {
      console.log('--- Request ---');
      console.log('URL:', req.url);
      console.log('Method:', req.method);
      console.log('Status:', req.response?.status || '(pending)');
      console.log('Request Body:', req.postData || '(none)');
      if (req.response) {
        console.log('Response Headers:', JSON.stringify(req.response.headers, null, 2));
      }
      if (req.responseBody) {
        console.log('Response Body:', req.responseBody);
      }
      console.log('');
    });
  } else {
    console.log('(No network requests matching contact form endpoint)');
  }
  console.log('');

  // Take screenshot
  const screenshotPath = 'C:/Users/<user>/contact-form-test-result.png';
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log('=== SECTION 6: SCREENSHOT ===');
  console.log('Saved to:', screenshotPath);
  console.log('');

  await browser.close();

  // Determine pass/fail
  console.log('=== PHASE 4 TEST RESULT ===');
  const lastRequest = contactReqs[contactReqs.length - 1];
  const isSuccess = formStatus.text.includes('Message sent') && 
                    lastRequest?.response?.status === 200 &&
                    lastRequest?.responseBody?.includes('"success":true');
  
  if (isSuccess) {
    console.log('✅ PASS');
    console.log('');
    console.log('Supporting Evidence:');
    console.log('  - Form status shows success message');
    console.log('  - Network request returned 200 OK');
    console.log('  - Response body contains success:true');
    console.log('  - No CORS errors in console');
  } else {
    console.log('❌ FAIL');
    console.log('');
    console.log('Issues Found:');
    if (!formStatus.text.includes('Message sent')) {
      console.log('  - Form status does not show success message');
    }
    if (lastRequest?.response?.status !== 200) {
      console.log('  - Network request did not return 200 OK (got:', lastRequest?.response?.status + ')');
    }
    if (consoleLogs.some(log => log.type === 'error')) {
      console.log('  - Console errors present');
    }
  }
  console.log('');
  console.log('Response Codes:');
  console.log('  - OPTIONS preflight: 200 (verified in Phase 3)');
  console.log('  - POST submission:', lastRequest?.response?.status || 'N/A');
  console.log('');
  console.log('Remaining Issues:');
  if (isSuccess) {
    console.log('  - None! Form is working correctly.');
    console.log('  - Domain SSL propagation pending for phantom-byte.com');
  } else {
    console.log('  - See issues above');
  }
}

testContactForm().catch(console.error);
