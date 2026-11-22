import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import { Type } from "@sinclair/typebox";
import puppeteer, { Browser, Page, ConsoleMessage, Response } from 'puppeteer';

interface BrowserState {
  browser: Browser | null;
  page: Page | null;
  consoleLogs: string[];
  networkRequests: Array<{
    url: string;
    method: string;
    status?: number;
    statusText?: string;
    requestHeaders?: Record<string, string>;
    responseHeaders?: Record<string, string>;
    requestBody?: string;
    responseBody?: string;
    timestamp: number;
  }>;
}

const state: BrowserState = {
  browser: null,
  page: null,
  consoleLogs: [],
  networkRequests: [],
};

async function ensureBrowser() {
  if (!state.browser) {
    state.browser = await puppeteer.launch({
      headless: 'new',
      args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
    });
  }
  if (!state.page) {
    state.page = await state.browser.newPage();
    await state.page.setViewport({ width: 1920, height: 1080 });
    
    // Capture console messages
    state.page.on('console', (msg: ConsoleMessage) => {
      const text = msg.text();
      const type = msg.type();
      state.consoleLogs.push(`[${type}] ${text}`);
    });

    // Capture network requests
    state.page.on('request', (request) => {
      const url = request.url();
      const method = request.method();
      const headers = request.headers();
      const postData = request.postData();
      
      state.networkRequests.push({
        url,
        method,
        requestHeaders: headers,
        requestBody: postData,
        timestamp: Date.now(),
      });
    });

    state.page.on('response', async (response: Response) => {
      const url = response.url();
      const lastRequest = state.networkRequests.filter(r => r.url === url).pop();
      if (lastRequest) {
        lastRequest.status = response.status();
        lastRequest.statusText = response.statusText();
        lastRequest.responseHeaders = response.headers();
        try {
          lastRequest.responseBody = await response.text();
        } catch {
          lastRequest.responseBody = '[Binary or unreadable response]';
        }
      }
    });
  }
  return state.page;
}

async function closeBrowser() {
  if (state.page) {
    await state.page.close();
    state.page = null;
  }
  if (state.browser) {
    await state.browser.close();
    state.browser = null;
  }
  state.consoleLogs = [];
  state.networkRequests = [];
}

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: 'browser_navigate',
    label: 'Browser Navigate',
    description: 'Navigate to a URL and load the page. Returns the full HTML source.',
    parameters: Type.Object({
      url: Type.String({ description: 'The URL to navigate to' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        state.consoleLogs = [];
        state.networkRequests = [];
        
        await page.goto(params.url, { waitUntil: 'networkidle0', timeout: 30000 });
        const html = await page.content();
        
        return {
          content: [{ type: 'text', text: JSON.stringify({
            success: true,
            url: params.url,
            html,
            consoleLogs: [...state.consoleLogs],
            networkRequests: state.networkRequests.map(r => ({
              url: r.url,
              method: r.method,
              status: r.status,
            })),
          }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_click',
    label: 'Browser Click',
    description: 'Click an element matching the given selector.',
    parameters: Type.Object({
      selector: Type.String({ description: 'CSS selector for the element to click' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        await page.click(params.selector);
        await new Promise(r => setTimeout(r, 1000));
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, selector: params.selector }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_fill',
    label: 'Browser Fill',
    description: 'Fill a form field with text.',
    parameters: Type.Object({
      selector: Type.String({ description: 'CSS selector for the input field' }),
      value: Type.String({ description: 'Text to fill' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        await page.type(params.selector, params.value);
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, selector: params.selector, value: params.value }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_evaluate',
    label: 'Browser Evaluate',
    description: 'Execute JavaScript in the page context and return the result.',
    parameters: Type.Object({
      script: Type.String({ description: 'JavaScript code to execute' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        const result = await page.evaluate((script) => {
          return Function(script)();
        }, params.script);
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, result }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_screenshot',
    label: 'Browser Screenshot',
    description: 'Take a screenshot of the current page.',
    parameters: Type.Object({
      path: Type.String({ description: 'File path to save the screenshot' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        await page.screenshot({ path: params.path, fullPage: true });
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, path: params.path }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_get_console',
    label: 'Browser Get Console',
    description: 'Get all console logs captured since last navigation.',
    parameters: Type.Object({}),
    async execute(_toolCallId, _params, _signal, _onUpdate, _ctx) {
      return {
        content: [{ type: 'text', text: JSON.stringify({ consoleLogs: [...state.consoleLogs] }, null, 2) }],
        details: {},
      };
    },
  });

  pi.registerTool({
    name: 'browser_get_network',
    label: 'Browser Get Network',
    description: 'Get all network requests captured since last navigation.',
    parameters: Type.Object({}),
    async execute(_toolCallId, _params, _signal, _onUpdate, _ctx) {
      return {
        content: [{ type: 'text', text: JSON.stringify({ networkRequests: [...state.networkRequests] }, null, 2) }],
        details: {},
      };
    },
  });

  pi.registerTool({
    name: 'browser_close',
    label: 'Browser Close',
    description: 'Close the browser and clear all logs.',
    parameters: Type.Object({}),
    async execute(_toolCallId, _params, _signal, _onUpdate, _ctx) {
      await closeBrowser();
      return {
        content: [{ type: 'text', text: JSON.stringify({ success: true }, null, 2) }],
        details: {},
      };
    },
  });

  pi.registerTool({
    name: 'browser_query_selector',
    label: 'Browser Query Selector',
    description: 'Query the DOM and return element details matching a selector.',
    parameters: Type.Object({
      selector: Type.String({ description: 'CSS selector to query' }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        const elements = await page.$$eval(params.selector, (els) => {
          return els.map((el) => {
            const element = el as HTMLElement;
            return {
              tag: element.tagName.toLowerCase(),
              id: element.id || null,
              className: element.className || null,
              text: element.innerText?.slice(0, 500) || null,
              html: element.outerHTML.slice(0, 2000),
              attributes: Array.from(element.attributes).map((attr) => ({
                name: attr.name,
                value: attr.value,
              })),
            };
          });
        });
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, selector: params.selector, elements }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  pi.registerTool({
    name: 'browser_submit_form',
    label: 'Browser Submit Form',
    description: 'Submit a form by clicking its submit button or triggering submit event.',
    parameters: Type.Object({
      formSelector: Type.String({ description: 'CSS selector for the form' }),
      submitSelector: Type.Optional(Type.String({ description: 'CSS selector for the submit button (optional)' })),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      try {
        const page = await ensureBrowser();
        
        if (params.submitSelector) {
          await page.click(params.submitSelector);
        } else {
          await page.$eval(params.formSelector, (form) => {
            (form as HTMLFormElement).submit();
          });
        }
        
        await new Promise(r => setTimeout(r, 2000));
        
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: true, formSelector: params.formSelector }, null, 2) }],
          details: {},
        };
      } catch (error: any) {
        return {
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: error.message }, null, 2) }],
          details: {},
        };
      }
    },
  });

  // Cleanup on exit
  pi.on('exit', async () => {
    await closeBrowser();
  });
}
