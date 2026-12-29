import { randomUUID } from 'node:crypto';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { Desktop, Zeish } from '@zeish/sdk';
import { z } from 'zod';

const guest = 'http://127.0.0.1:8900';
// Only the guest data plane is used. The SDK constructor's placeholder never
// leaves this process. The connection carries a fork owner token, not a Cloud key.
const zeish = new Zeish({ apiUrl: guest, apiKey: 'local-guest' });
const plane = zeish.backend.dataPlane(guest);
const ownerToken = randomUUID();
const desktop = new Desktop({
  unary(_name, invoke, options) {
    return invoke(plane, { timeoutMs: 25000, headers: options?.headers });
  },
}).withOwner(ownerToken);

let screen;
function getScreen() {
  screen ??= desktop.openSession({ scope: 'fork', ownerToken, viewport: [1280, 800] }).catch(error => {
    screen = undefined;
    throw error;
  });
  return screen;
}

function text(message) {
  return { type: 'text', text: message };
}

function image(screenshot) {
  return {
    type: 'image',
    mimeType: 'image/png',
    data: Buffer.from(screenshot.data).toString('base64'),
  };
}

const server = new McpServer({ name: 'zeish-screen', version: '1.0.0' });
server.registerTool('screen_info', {
  description: 'Open or identify this agent’s private Zeish desktop, and tell the user how to watch it.',
}, async () => {
  const { display, displayNumber, viewportWidth, viewportHeight } = await getScreen();
  const port = 6080 + displayNumber;
  return { content: [text(`Screen ${display} (${viewportWidth}×${viewportHeight}). To watch it, the user forwards port ${port} over Zeish SSH and opens http://localhost:${port}/vnc.html.`)] };
});

server.registerTool('screenshot', {
  description: 'Take a screenshot of this agent’s private desktop.',
}, async () => {
  const { display } = await getScreen();
  return { content: [image(await desktop.screenshot(display))] };
});

const pixel = z.number().int().nonnegative();
const point = { x: pixel, y: pixel };
const button = z.enum(['left', 'middle', 'right']);
const action = z.discriminatedUnion('type', [
  z.object({ type: z.literal('click'), ...point, button: button.optional(), count: z.union([z.literal(1), z.literal(2)]).optional() }),
  z.object({ type: z.literal('move'), ...point }),
  z.object({ type: z.literal('scroll'), ...point, direction: z.enum(['up', 'down', 'left', 'right']), amount: z.number().int().min(1).max(20).optional() }),
  z.object({ type: z.literal('text'), text: z.string().max(4000) }),
  z.object({ type: z.literal('key'), key: z.string().min(1).max(64) }),
]);

server.registerTool('computer', {
  description: 'Use the private desktop’s mouse and keyboard, then see the resulting screen. Use X11 key names such as Return, Escape, or ctrl+l.',
  inputSchema: { actions: z.array(action).min(1).max(20) },
}, async ({ actions }) => {
  const { display } = await getScreen();
  const result = await desktop.act(actions, { display, bindUnmappedCharacters: true });
  return {
    isError: !result.ok,
    content: [
      text(result.ok ? `Completed ${result.actionCount} actions on ${display}.` : result.error),
      ...(result.screenshot ? [image(result.screenshot)] : []),
    ],
  };
});

server.registerTool('open_browser', {
  description: 'Open a browser window on this agent’s private desktop.',
  inputSchema: { url: z.url({ protocol: /^https?$/ }).optional() },
}, async ({ url = '' }) => {
  const { display } = await getScreen();
  await desktop.newWindow(url, display);
  return { content: [text(`Browser opened on ${display}.`)] };
});

server.registerTool('launch', {
  description: 'Start a graphical program on this agent’s private desktop.',
  inputSchema: {
    command: z.string().min(1),
    args: z.array(z.string()).max(30).default([]),
  },
}, async ({ command, args }) => {
  const { display, displayNumber } = await getScreen();
  const child = spawn(command, args, {
    detached: true,
    stdio: 'ignore',
    env: {
      ...process.env,
      DISPLAY: `:${displayNumber}`,
      XAUTHORITY: process.env.XAUTHORITY || '/run/zeish/Xauthority',
    },
  });
  await once(child, 'spawn');
  child.unref();
  return { content: [text(`Program started on ${display}.`)] };
});

let closing = false;
async function shutdown() {
  if (closing) return;
  closing = true;
  try {
    const current = await screen;
    if (current) await desktop.closeSession(current.display, { ownerToken });
  } catch (error) {
    console.error('Could not close the agent desktop:', error.message);
  } finally {
    await zeish.close();
    process.exit(0);
  }
}

process.stdin.once('end', shutdown);
process.once('SIGTERM', shutdown);
process.once('SIGINT', shutdown);
await server.connect(new StdioServerTransport());
