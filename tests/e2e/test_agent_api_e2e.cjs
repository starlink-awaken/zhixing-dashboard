const http = require('http');
const assert = require('assert/strict');

function get(path) {
  return new Promise((resolve, reject) => {
    http.get(`http://127.0.0.1:43191${path}`, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          resolve({ status: res.statusCode, data: JSON.parse(data) });
        } catch (e) {
          reject(new Error(`Failed to parse JSON for ${path}: ${data}`));
        }
      });
    }).on('error', reject);
  });
}

(async () => {
  console.log('🚀 Starting Agent Perception API Suite E2E Test...');

  // 1. 测试 /api/v1/agent/panorama
  console.log('🔍 Testing /api/v1/agent/panorama...');
  const resPano = await get('/api/v1/agent/panorama');
  assert.equal(resPano.status, 200, 'HTTP 200 required');
  assert.equal(resPano.data.read_only, true, 'read_only must be true');
  assert.equal(resPano.data.instruction_capable, false, 'no mutation instruction allowed');
  const panoData = resPano.data.data;
  assert.equal(panoData.service, 'zhixing-agent-panorama');
  assert.equal(panoData.sovereign_planes.length, 9, 'Must have exactly 9 sovereign planes');
  assert(panoData.live_loops.value_reinforcement, 'Value loop must exist');
  assert(panoData.live_loops.execution_control, 'Execution control loop must exist');
  assert(panoData.live_loops.meta_governance, 'Meta governance loop must exist');
  console.log('✅ /api/v1/agent/panorama PASSED (9 planes verified)');

  // 2. 测试 /api/v1/agent/capabilities
  console.log('🔍 Testing /api/v1/agent/capabilities...');
  const resCap = await get('/api/v1/agent/capabilities');
  assert.equal(resCap.status, 200, 'HTTP 200 required');
  const capData = resCap.data.data;
  assert.equal(capData.service, 'zhixing-agent-capabilities');
  assert(capData.roles.length >= 5, 'Must contain core roles');
  assert.equal(capData.business_domains.length, 5, 'Must contain 5 business domains');
  assert.equal(capData.bos_services.total_services, 306, 'Must match 306 BOS services');
  assert.equal(capData.bos_services.total_tools, 1257, 'Must match 1257 tools');
  console.log('✅ /api/v1/agent/capabilities PASSED (roles, domains, BOS services verified)');

  // 3. 测试 /api/v1/agent/next-actions
  console.log('🔍 Testing /api/v1/agent/next-actions...');
  const resAct = await get('/api/v1/agent/next-actions');
  assert.equal(resAct.status, 200, 'HTTP 200 required');
  const actData = resAct.data.data;
  assert.equal(actData.service, 'zhixing-agent-next-actions');
  assert(actData.legal_actions.length >= 3, 'Must contain legal actions');
  assert(actData.active_action_id, 'Must have active action pointer');
  console.log('✅ /api/v1/agent/next-actions PASSED (legal actions & commands verified)');

  // 4. 测试 /api/v1/agent/entity?id=vision:VISION-2029
  console.log('🔍 Testing /api/v1/agent/entity?id=vision:VISION-2029...');
  const resEnt = await get('/api/v1/agent/entity?id=vision:VISION-2029');
  assert.equal(resEnt.status, 200, 'HTTP 200 required');
  const entData = resEnt.data.data;
  assert.equal(entData.service, 'zhixing-agent-entity-inspector');
  assert.equal(entData.entity.id, 'vision:VISION-2029');
  assert(Array.isArray(entData.downstream_effects), 'Must have downstream effects array');
  assert(entData.downstream_effects.length > 0, 'Must have downstream influences');
  console.log('✅ /api/v1/agent/entity PASSED (provenance & downstream verified)');

  console.log('🎉 ALL Agent Perception API E2E tests PASSED 100%!');
})().catch(err => {
  console.error('❌ Test failed:', err);
  process.exit(1);
});
