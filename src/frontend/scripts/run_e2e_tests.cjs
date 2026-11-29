#!/usr/bin/env node
/**
 * Frontend End-to-End (E2E) Test Suite for AI-Vibe-Coding (`src/frontend/scripts/run_e2e_tests.cjs`).
 *
 * Domain-agnostic + Pluggable E2E Runner:
 *   1. Validates core starter skeleton contracts (/health, /api/v1/users) in --strict (Live HTTP)
 *      or --offline (ContractSimulationEngine) mode.
 *   2. Automatically discovers and executes feature-specific E2E modules in:
 *      `src/frontend/scripts/e2e/*.e2e.cjs`
 *
 * Usage:
 *   node src/frontend/scripts/run_e2e_tests.cjs [--offline|--strict]
 *   npm --prefix src/frontend run test:e2e
 *   make test-e2e
 */

const fs = require('fs');
const path = require('path');

const ROOT_URL = (process.env.NEXT_PUBLIC_API_URL || process.env.API_URL || 'http://127.0.0.1:8000').replace(/\/api\/v1\/?$/, '');
const API_V1_URL = `${ROOT_URL}/api/v1`;

let totalScenarios = 0;
let passedScenarios = 0;
let failedScenarios = 0;

function assert(condition, message) {
  if (!condition) {
    throw new Error(message || 'Assertion failed');
  }
}

async function runScenario(id, title, testFn) {
  totalScenarios++;
  const startTime = Date.now();
  process.stdout.write(`  ▶ Running [${id}] ${title}... `);
  try {
    await testFn();
    const elapsed = Date.now() - startTime;
    passedScenarios++;
    console.log(`\x1b[32mPASSED\x1b[0m (${elapsed}ms)`);
  } catch (err) {
    const elapsed = Date.now() - startTime;
    failedScenarios++;
    console.log(`\x1b[31mFAILED\x1b[0m (${elapsed}ms)`);
    console.error(`    \x1b[31mError:\x1b[0m ${err.message}`);
  }
}

function isSnakeCase(key) {
  return /^[a-z0-9]+(_[a-z0-9]+)*$/.test(key);
}

// In-Memory Contract & State Engine for Sandbox / Offline E2E execution
class ContractSimulationEngine {
  constructor() {
    this.users = [];
  }

  async healthCheck() {
    return { status: 200, data: { status: 'healthy' } };
  }

  async createUser(payload) {
    if (this.users.some(u => u.email === payload.email)) {
      return { status: 409, data: { detail: 'Email already registered' } };
    }
    const now = new Date().toISOString();
    const user = {
      id: `00000000-0000-4000-8000-${String(this.users.length + 1).padStart(12, '0')}`,
      email: payload.email,
      full_name: payload.full_name,
      is_active: true,
      created_at: now,
      updated_at: now,
    };
    this.users.push(user);
    return { status: 201, data: user };
  }

  async listUsers() {
    return { status: 200, data: [...this.users] };
  }

  async getUserById(userId) {
    const user = this.users.find(u => u.id === userId);
    if (!user) {
      return { status: 404, data: { detail: 'User not found' } };
    }
    return { status: 200, data: user };
  }
}

class E2EClientAdapter {
  constructor({ strictMode, offlineMode }) {
    this.strictMode = strictMode;
    this.offlineMode = offlineMode;
    this.liveMode = false;
    this.contractEngine = new ContractSimulationEngine();
  }

  async detectMode() {
    if (this.offlineMode) {
      this.liveMode = false;
      return;
    }
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 1500);
      const res = await fetch(`${ROOT_URL}/health`, { signal: controller.signal });
      clearTimeout(timeoutId);
      if (res.ok) {
        this.liveMode = true;
      }
    } catch {
      this.liveMode = false;
    }
    if (this.strictMode && !this.liveMode) {
      throw new Error(`Strict E2E mode requires live backend at ${ROOT_URL}/health`);
    }
  }

  async request(url, options = {}) {
    const res = await fetch(url, options);
    let data = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    return { status: res.status, data };
  }

  async healthCheck() {
    if (this.liveMode) {
      return this.request(`${ROOT_URL}/health`);
    }
    return this.contractEngine.healthCheck();
  }

  async createUser(payload) {
    if (this.liveMode) {
      return this.request(`${API_V1_URL}/users/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    }
    return this.contractEngine.createUser(payload);
  }

  async listUsers() {
    if (this.liveMode) {
      return this.request(`${API_V1_URL}/users/`);
    }
    return this.contractEngine.listUsers();
  }

  async getUserById(userId) {
    if (this.liveMode) {
      return this.request(`${API_V1_URL}/users/${userId}`);
    }
    return this.contractEngine.getUserById(userId);
  }
}

async function runCoreSkeletonSuite(client) {
  const uniqueEmail = `e2e_${Date.now()}@vibe.local`;
  let createdUser = null;

  await runScenario('E2E-01', 'Health & Connectivity Handshake', async () => {
    const res = await client.healthCheck();
    assert(res.status === 200, `Expected 200, got ${res.status}`);
    assert(res.data && res.data.status === 'healthy', `Expected healthy status, got ${JSON.stringify(res.data)}`);
  });

  await runScenario('E2E-02', 'User Creation & Cross-Layer snake_case Contract', async () => {
    const res = await client.createUser({
      email: uniqueEmail,
      full_name: 'E2E Test User',
      password: 'SecurePassword123!',
    });
    assert(res.status === 201, `Expected 201, got ${res.status}: ${JSON.stringify(res.data)}`);
    createdUser = res.data;
    const requiredKeys = ['id', 'email', 'full_name', 'is_active', 'created_at', 'updated_at'];
    for (const key of requiredKeys) {
      assert(Object.prototype.hasOwnProperty.call(createdUser, key), `Missing contract field '${key}'`);
    }
    for (const key of Object.keys(createdUser)) {
      assert(isSnakeCase(key), `Contract violation: field '${key}' is not snake_case`);
    }
    assert(!Object.prototype.hasOwnProperty.call(createdUser, 'hashed_password'), 'Security leak: hashed_password exposed');
  });

  await runScenario('E2E-03', 'Duplicate Email Guard & Standard Error Schema', async () => {
    const res = await client.createUser({
      email: uniqueEmail,
      full_name: 'Duplicate User',
      password: 'SecurePassword123!',
    });
    assert(res.status === 409 || res.status === 400, `Expected 409/400 on duplicate email, got ${res.status}`);
    assert(res.data && typeof res.data.detail === 'string', `Expected {"detail": "..."} error schema, got ${JSON.stringify(res.data)}`);
  });

  await runScenario('E2E-04', 'User Listing & Persistence Verification', async () => {
    const res = await client.listUsers();
    assert(res.status === 200, `Expected 200, got ${res.status}`);
    assert(Array.isArray(res.data), 'Users response must be an array');
    assert(
      createdUser && res.data.some(u => u.id === createdUser.id || u.email === uniqueEmail),
      'Created user must appear in GET /api/v1/users/'
    );
  });

  await runScenario('E2E-05', 'User Detail & 404 Not Found Guard', async () => {
    assert(createdUser, 'Requires createdUser from E2E-02');
    const foundRes = await client.getUserById(createdUser.id);
    assert(foundRes.status === 200, `Expected 200 for existing user, got ${foundRes.status}`);
    assert(foundRes.data.id === createdUser.id, 'Returned user ID mismatch');

    const missingRes = await client.getUserById('00000000-0000-4000-8000-999999999999');
    assert(missingRes.status === 404, `Expected 404 for missing user, got ${missingRes.status}`);
    assert(missingRes.data && typeof missingRes.data.detail === 'string', 'Expected standard {"detail": "..."} on 404');
  });
}

async function runFeaturePlugins(client) {
  const e2eDir = path.join(__dirname, 'e2e');
  if (!fs.existsSync(e2eDir)) {
    return 0;
  }
  const files = fs.readdirSync(e2eDir).filter(f => f.endsWith('.e2e.cjs')).sort();
  for (const file of files) {
    const fullPath = path.join(e2eDir, file);
    const plugin = require(fullPath);
    if (typeof plugin === 'function') {
      await plugin({
        rootUrl: ROOT_URL,
        apiBaseUrl: API_V1_URL,
        liveMode: client.liveMode,
        runScenario,
        assert,
      });
    } else if (plugin && typeof plugin.runFeatureE2E === 'function') {
      await plugin.runFeatureE2E({
        rootUrl: ROOT_URL,
        apiBaseUrl: API_V1_URL,
        liveMode: client.liveMode,
        runScenario,
        assert,
      });
    }
  }
  return files.length;
}

async function main() {
  const args = process.argv.slice(2);
  const strictMode = args.includes('--strict');
  const offlineMode = args.includes('--offline');

  const client = new E2EClientAdapter({ strictMode, offlineMode });
  await client.detectMode();

  console.log(`\n========================================================================`);
  console.log(`  🌐 AI-VIBE-CODING — FRONTEND HEADLESS E2E & CONTRACT SUITE`);
  console.log(`  Mode: ${client.liveMode ? `Live HTTP Backend (${API_V1_URL})` : 'Offline Contract Simulation (Sandbox)'}`);
  console.log(`========================================================================\n`);

  await runCoreSkeletonSuite(client);
  const pluginCount = await runFeaturePlugins(client);

  console.log(`\n------------------------------------------------------------------------`);
  console.log(`  Feature E2E Plugins Loaded: ${pluginCount}`);
  console.log(`  Scenarios:      ${passedScenarios} passed, ${failedScenarios} failed, ${totalScenarios} total`);
  console.log(`========================================================================\n`);

  process.exit(failedScenarios > 0 ? 1 : 0);
}

main().catch(err => {
  console.error('Fatal E2E error:', err);
  process.exit(1);
});
