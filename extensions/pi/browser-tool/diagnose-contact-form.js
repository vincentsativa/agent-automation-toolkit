const puppeteer = require('puppeteer');

async function diagnoseContactForm() {
  console.log('=== PHASE 1 DIAGNOSIS: Contact Form Analysis ===\n');
  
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
      location: msg.location(),
    });
  });

  // Capture network requests
  const networkRequests = [];
  page.on('request', (request) => {
    networkRequests.push({
      type: 'request',
      url: request.url(),
      method: request.method(),
      headers: request.headers(),
      postData: request.postData(),
      timestamp: Date.now(),
    });
  });

  page.on('response', async (response) => {
    const url = response.url();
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
    } else {
      networkRequests.push(networkEntry);
    }
  });

  // Navigate to the page
  console.log('1. Navigating to https://phantom-byte.com...\n');
  await page.goto('https://phantom-byte.com', { waitUntil: 'networkidle0', timeout: 30000 });
  
  // Scroll to contact section
  await page.evaluate(() => {
    document.querySelector('#contact')?.scrollIntoView({ behavior: 'smooth' });
  });
  await new Promise(r => setTimeout(r, 1000));

  // Extract form HTML
  console.log('=== SECTION 1: CONTACT FORM HTML ===');
  const formHTML = await page.$eval('#contact', el => el.outerHTML);
  console.log(formHTML);
  console.log('');

  // Extract form details
  console.log('=== SECTION 2: FORM ATTRIBUTES ===');
  const formDetails = await page.evaluate(() => {
    const form = document.querySelector('#contactForm');
    if (!form) return { error: 'Form not found' };
    
    return {
      id: form.id,
      action: form.action || '(none - uses JavaScript)',
      method: form.method || 'GET (default)',
      inputs: Array.from(form.querySelectorAll('input, textarea, select')).map(input => ({
        tag: input.tagName.toLowerCase(),
        id: input.id,
        name: input.name,
        type: input.type,
        required: input.required,
        placeholder: input.placeholder,
        classes: input.className,
        dataAttributes: Array.from(input.attributes)
          .filter(attr => attr.name.startsWith('data-'))
          .map(attr => ({ name: attr.name, value: attr.value })),
      })),
      buttons: Array.from(form.querySelectorAll('button, input[type="submit"]')).map(btn => ({
        tag: btn.tagName.toLowerCase(),
        type: btn.type,
        text: btn.textContent?.trim(),
        id: btn.id,
        classes: btn.className,
        disabled: btn.disabled,
      })),
      hiddenInputs: Array.from(form.querySelectorAll('input[type="hidden"]')).map(input => ({
        id: input.id,
        name: input.name,
        value: input.value,
      })),
    };
  });
  console.log(JSON.stringify(formDetails, null, 2));
  console.log('');

  // Check for inline event handlers and listeners
  console.log('=== SECTION 3: JAVASCRIPT ANALYSIS ===');
  const jsAnalysis = await page.evaluate(() => {
    const form = document.querySelector('#contactForm');
    if (!form) return { error: 'Form not found' };
    
    // Check for inline handlers
    const inlineHandlers = {};
    form.querySelectorAll('*').forEach(el => {
      ['onsubmit', 'onclick', 'onchange', 'oninput'].forEach(event => {
        if (el[event]) {
          inlineHandlers[el.tagName + (el.id ? '#' + el.id : '') + '.' + el.className] = {
            [event]: typeof el[event] === 'function' ? '[function]' : el[event],
          };
        }
      });
    });

    // Get all scripts on page
    const scripts = Array.from(document.querySelectorAll('script[src], script:not([src])')).map(s => ({
      src: s.src || '(inline)',
      text: s.src ? '' : s.textContent?.slice(0, 2000),
    }));

    return {
      formHasSubmitListener: 'Checking via network...',
      inlineHandlers,
      scripts,
    };
  });
  console.log('Scripts on page:', jsAnalysis.scripts.map(s => s.src || 'inline').join(', '));
  console.log('');

  // Extract the full page source for complete JS analysis
  const pageSource = await page.content();
  const scriptMatch = pageSource.match(/<script>([\s\S]*?)<\/script>/g);
  console.log('=== SECTION 4: INLINE SCRIPTS ===');
  if (scriptMatch) {
    scriptMatch.forEach((script, i) => {
      const cleanScript = script.replace(/<\/?script>/g, '');
      if (cleanScript.includes('contactForm') || cleanScript.includes('fetch') || cleanScript.includes('submit')) {
        console.log(`--- Script ${i + 1} (relevant to form) ---`);
        console.log(cleanScript.trim());
        console.log('');
      }
    });
  }

  // Clear logs before form submission
  consoleLogs.length = 0;
  networkRequests.length = 0;

  // Fill and submit the form
  console.log('=== SECTION 5: FORM SUBMISSION TEST ===');
  console.log('Filling form with test data...\n');
  
  await page.type('#contactName', 'Test User');
  await page.type('#contactEmail', '[REDACTED_EMAIL]');
  await page.type('#contactMessage', 'Test message');
  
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

  console.log('Form status message:', formStatus);
  console.log('');

  // Get console logs
  console.log('=== SECTION 6: CONSOLE LOGS ===');
  if (consoleLogs.length > 0) {
    consoleLogs.forEach(log => {
      console.log(`[${log.type}] ${log.text}`);
    });
  } else {
    console.log('(No console logs)');
  }
  console.log('');

  // Get network requests
  console.log('=== SECTION 7: NETWORK REQUESTS ===');
  const contactReqs = networkRequests.filter(r => r.url.includes('contact') || r.url.includes('capture-server'));
  if (contactReqs.length > 0) {
    contactReqs.forEach(req => {
      console.log('--- Request ---');
      console.log('URL:', req.url);
      console.log('Method:', req.method);
      console.log('Status:', req.response?.status || '(pending)');
      console.log('Request Body:', req.postData || '(none)');
      console.log('Response:', req.response ? {
        status: req.response.status,
        statusText: req.response.statusText,
        headers: req.response.headers,
      } : '(no response captured)');
      console.log('');
    });
  } else {
    console.log('(No network requests matching contact form endpoint)');
  }
  console.log('');

  // Analyze the endpoint
  console.log('=== SECTION 8: ENDPOINT ANALYSIS ===');
  const endpointAnalysis = {
    endpoint: 'https://capture-server-mvcy5omgra-uc.a.run.app/api/contact-form',
    service: 'Google Cloud Run (capture-server)',
    method: 'POST',
    contentType: 'application/json',
    payload: {
      name: 'Test User',
      email: '[REDACTED_EMAIL]',
      message: 'Test message',
    },
  };
  console.log(JSON.stringify(endpointAnalysis, null, 2));
  console.log('');

  // Take screenshot
  const screenshotPath = 'C:/Users/<user>/contact-form-result.png';
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log('=== SECTION 9: SCREENSHOT ===');
  console.log('Saved to:', screenshotPath);
  console.log('');

  await browser.close();

  console.log('=== PHASE 1 DIAGNOSIS COMPLETE ===');
}

diagnoseContactForm().catch(console.error);
