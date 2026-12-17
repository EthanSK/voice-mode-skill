// node --test scripts/test-voice-startup.cjs runs the installed operation with fake native controls only. — GPT-6.3 Astra
const {test} = require('node:test')
const assert = require('node:assert/strict')
const initialize = eval(require('node:fs').readFileSync(__dirname + '/voice-startup.js', 'utf8'))
const threadId = 'first'
const rejected = speed => ({isError:true, content:[{text:'The destination model does not advertise the requested speed "' + speed + '".'}]})
const ok = data => ({content:[{type:'text', text:JSON.stringify(data)}]})
const saved = speed => ({threadId, hostId:'local', speed, serviceTier:speed === 'fast' ? 'priority' : 'ultrafast'})

function fixture(model = 'automatic') {
  const state = {thread:threadId, created:1, session:'session', tier:'default', model,
    claims:0, writes:0, turns:1, speech:0, setupStates:[], speedTiers:null,
    launch:{pid:'3', outcome:'physical-input-changed'}, hchatInstalled:true}
  const chat = {id:threadId, hostId:'local', createdAt:1, model, kind:'codex', status:{type:'active'}}
  const setup = {state:'unavailable'}
  const prefs = {speed:'ultrafast', model, reasoning:'high'}
  const identity = {status:'active', call:'FIRST:SESSION:3'}
  const calls = []
  const cache = {}
  const ctx = {state, chat, setup, prefs, identity, calls, grant:{speed:'fast'},
    respond:speed => ok(saved(speed)), onRead:()=>{}, onClaim:()=>{}}
  const operations = Object.fromEntries(['voice.identity','voice.startup','settings.read','voice.claimStartup']
    .map(k=>[k,{kind:k==='voice.claimStartup'?'action':'read',availability:'conditional'}]))
  async function hchat({operation, arguments:args}) {
    if (operation.startsWith('voice.') && operation !== 'voice.identity') assert.equal(args.call, identity.call)
    let result = {'voice.identity':identity, 'voice.startup':setup, 'settings.read':{settings:{voiceDefaults:prefs}}}[operation]
    if (operation === 'voice.claimStartup') {
      state.claims++
      ctx.onClaim()
      result = {...setup,state:ctx.claimState ?? 'claimed',remaining:ctx.grant}
    }
    return {structuredContent:structuredClone({request:{id:'a',operation}, receipt:{id:'a',state:'confirmed',result}})}
  }
  ctx.tools = {
    exec_command:async()=>({exit_code:0,output:JSON.stringify(state)}),
    mcp__hchat__hchat_capabilities:async()=>({structuredContent:{operations}}),
    mcp__hchat__hchat_read:hchat, mcp__hchat__hchat_run:hchat,
    mcp__codex_app__read_thread:async()=>{ctx.onRead(); return ok({thread:chat})},
    mcp__codex_app__set_thread_speed:async args=>{
      calls.push(args.speed)
      assert.deepEqual(args,{threadId,hostId:'local',speed:args.speed})
      state.writes++
      return ctx.respond(args.speed)
    }
  }
  ctx.run = ()=>initialize({tools:ctx.tools, threadId, load:k=>cache[k], store:(k,v)=>cache[k]=v})
  ctx.ready = ()=>Object.assign(setup,{state:'ready',target:{model,speed:'fast'},expiresAtMs:Date.now()+30000})
  return ctx
}

test('late handoff, saved Fast is a target and a Fast-only listing avoids a rejected write',async()=>{
  for (const policy of ['fast','ultrafast']) {
    const f = fixture('gpt-6.3-astra')
    f.state.speedTiers = ['fast']
    f.prefs.speed = policy
    assert.equal((await f.run()).serviceTier,'priority')
    await f.run()
    assert.deepEqual(f.calls,['fast'])
    assert.equal(f.state.claims,0)
  }
})
test('the same model follows newly advertised speeds and respects explicit Fast',async()=>{
  for (const policy of ['ultrafast','fast']) {
    const f = fixture('gpt-6.3-astra')
    f.state.speedTiers = ['fast','ultrafast']
    f.prefs.speed = policy
    assert.equal((await f.run()).speed,policy)
    assert.deepEqual(f.calls,[policy])
  }
})
test('exact refused inspection permits one independent native save and no claim',async()=>{
  for (const state of ['unconfirmed','unavailable']) {
    const f=fixture()
    f.setup.state=state
    f.state.speedTiers=['fast']
    f.state.launch={pid:'3',outcome:'modelBarUnconfirmed',inspectionRefused:true}
    f.onRead=()=>f.state.setupStates=[state]
    assert.equal((await f.run()).serviceTier,'priority')
    await f.run()
    assert.equal(f.state.claims,0)
    assert.deepEqual(f.calls,['fast'])
  }
})
test('no stale authority, changed inspection, mismatched process, missing tier or uncertain setup',async()=>{
  for (const change of [f=>f.state.setupStates=['ready'],f=>f.state.setupStates=['finished'],
      f=>f.state.launch.pid='4',f=>f.state.launch=null,f=>f.state.speedTiers=[],f=>f.setup.expiresAtMs=1,
      f=>f.onRead=()=>delete f.state.launch.inspectionRefused,f=>f.onRead=()=>f.setup.state='unavailable',
      f=>f.onRead=()=>f.state.speedTiers=['fast'],f=>f.onRead=()=>f.state.writes++,
      f=>f.onRead=()=>f.state.setupStates=['ready'],f=>f.onRead=()=>f.state.speech++]) {
    const f=fixture()
    f.setup.state='unconfirmed'
    f.state.launch={pid:'3',outcome:'modelBarUnconfirmed',inspectionRefused:true}
    change(f)
    assert.equal((await f.run()).status,'stopped')
    assert.deepEqual(f.calls,[])
    assert.equal(f.state.claims,0)
  }
})
test('a missing app can leave a registered connector, and an expired grant cannot be repurposed',async()=>{
  const absent=fixture()
  absent.state.hchatInstalled=false
  absent.tools.mcp__hchat__hchat_capabilities=()=>{throw Error('not installed')}
  assert.equal((await absent.run()).speed,'ultrafast')
  const expired=fixture()
  expired.state.setupStates=['ready']
  assert.equal((await expired.run()).status,'stopped')
  assert.deepEqual(expired.calls,[])
})
test('no integration: use the active initial local session, verify Ultrafast',async()=>{
  const f = fixture()
  delete f.tools.mcp__hchat__hchat_capabilities
  f.state.hchatInstalled = false
  assert.equal((await f.run()).serviceTier,'ultrafast')
  assert.deepEqual(f.calls,['ultrafast'])
})
test('definitive rejection then verified Fast, never a third attempt',async()=>{
  const f = fixture()
  f.respond = speed => speed === 'ultrafast' ? rejected(speed) : ok(saved(speed))
  assert.equal((await f.run()).fallback,true)
  await f.run()
  assert.deepEqual(f.calls,['ultrafast','fast'])
})
for (const [label,response] of Object.entries({
  'timeout':()=>{throw Error('timeout')}, 'unknown':()=>({isError:true,content:[{text:'temporarily unavailable'}]}),
  'wrong chat':s=>ok({...saved(s),threadId:'another'}), 'wrong host':s=>ok({...saved(s),hostId:'elsewhere'}),
  'wrong speed':()=>ok(saved('fast')), 'wrong tier':s=>ok({...saved(s),serviceTier:'priority'})
})) test(label+' never permits fallback or retry',async()=>{
  const f=fixture()
  f.respond=response
  assert.equal((await f.run()).status,'stopped')
  await f.run()
  assert.deepEqual(f.calls,['ultrafast'])
})
for (const [label,change] of Object.entries({
  'manual selection':f=>f.state.tier='priority', 'new speech':f=>f.state.speech++,
  'call replacement':f=>f.identity.call='FIRST:OTHER:3', 'model change':f=>f.chat.model='other',
  'new preference':f=>f.prefs.speed='standard', 'competing setup':f=>f.ready()
})) test(label+' between rejection and fallback wins',async()=>{
  const f=fixture()
  f.respond=s=>{change(f);return rejected(s)}
  assert.equal((await f.run()).status,'stopped')
  assert.deepEqual(f.calls,['ultrafast'])
})
for (const state of ['unconfirmed','finished','claimed','unknown']) test(state+' cannot start an independent write',async()=>{
  const f=fixture()
  f.setup.state=state
  await f.run()
  assert.deepEqual(f.calls,[])
  assert.equal(f.state.claims,0)
})
test('pending can become ready once, never replay the grant',async()=>{
  const f=fixture()
  f.setup.state='pending'
  assert.equal((await f.run()).status,'pending')
  assert.deepEqual(f.calls,[])
  f.ready()
  f.state.turns++
  f.state.pending=1
  assert.equal((await f.run()).speed,'fast')
  await f.run()
  assert.equal(f.state.claims,1)
  assert.deepEqual(f.calls,['fast'])
})
test('a live grant needs no launch log and cannot override unsupported speed',async()=>{
  for (const supported of [true,false]) {
    const f=fixture()
    f.state.launch=null
    f.state.speedTiers=supported?['fast']:[]
    f.ready()
    await f.run()
    assert.equal(f.state.claims,Number(supported))
    assert.deepEqual(f.calls,supported?['fast']:[])
  }
})
test('pending stops after the second handoff',async()=>{
  const f=fixture()
  f.setup.state='pending'
  await f.run()
  assert.equal((await f.run()).status,'stopped')
  f.ready()
  await f.run()
  assert.equal(f.state.claims,0)
})
test('no independent promotion or fallback after claim',async()=>{
  const f=fixture()
  f.ready()
  f.setup.target.speed=f.grant.speed='ultrafast'
  f.respond=rejected
  assert.equal((await f.run()).status,'stopped')
  assert.deepEqual(f.calls,['ultrafast'])
})
test('claimed speed requires remaining field, model, deadline and certainty',async()=>{
  for (const change of [f=>f.grant={},f=>f.claimState='unconfirmed',f=>f.setup.target.model='different',
      f=>f.setup.expiresAtMs=0,f=>f.onClaim=()=>{f.chat.model='other'},f=>f.onClaim=()=>{f.setup.expiresAtMs=0}]) {
    const f=fixture()
    f.ready()
    change(f)
    await f.run()
    await f.run()
    assert.deepEqual(f.calls,[])
    assert.ok(f.state.claims<=1)
  }
})
test('respect preferences, current speed, identity and earlier attempts',async()=>{
  for (const change of [f=>f.prefs.speed='standard',f=>f.prefs.speed='preserve',f=>f.state.tier='priority',
      f=>f.state.tier='ultrafast',f=>f.state.tier=undefined,f=>f.state.claims++,f=>f.state.writes++,
      f=>f.state.thread='other',f=>f.chat.hostId='remote',f=>f.state.launch=null,f=>f.identity.status='ended',
      f=>delete f.tools.mcp__hchat__hchat_capabilities]) {
    const f=fixture()
    change(f)
    await f.run()
    assert.deepEqual(f.calls,[])
  }
})
test('Fast rejection and incorrect Fast readback are terminal',async()=>{
  for (const response of [rejected,()=>ok({...saved('fast'),serviceTier:null})]) {
    const f=fixture()
    f.respond=s=>s==='ultrafast'?rejected(s):response(s)
    assert.equal((await f.run()).status,'stopped')
    await f.run()
    assert.deepEqual(f.calls,['ultrafast','fast'])
  }
})

test('pending history survives a fresh tool session',async()=>{
  const f=fixture()
  Object.assign(f.state,{turns:2,pending:1})
  f.ready()
  assert.equal((await f.run()).speed,'fast')
  assert.equal(f.state.claims,1)
})
test('simultaneous calls in one session cannot both write',async()=>{
  const f=fixture()
  await Promise.all([f.run(), f.run()])
  assert.deepEqual(f.calls,['ultrafast'])
})
test('preserve a newer native speed even if local history is behind',async()=>{
  const f=fixture()
  f.chat.serviceTier='priority'
  await f.run()
  assert.deepEqual(f.calls,[])
})
