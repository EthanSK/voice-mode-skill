// Run from functions.exec after pinning and the opening read. Use only native chat tools for changes.
// Ethan’s “set it and then check it” is one operation, even on a late first handoff.
// Found and fixed by GPT-6.3 Astra. — GPT-6.3 Astra
(async function initializeVoiceSpeed({tools, load, store, threadId}) {
  const key = 'voice-speed:' + threadId
  const previous = load(key)
  if (previous && previous.status !== 'pending') return previous
  store(key, {status: 'checking'})
  const finish = result => { store(key, result); return result }
  const stop = reason => finish({status: 'stopped', reason})
  const tiers = {standard: null, fast: 'priority', ultrafast: 'ultrafast'}
  let stage = 'checking startup'
  try {
    const initial = await snapshot()
    if (initial.stop) return stop(initial.stop)
    const {thread, model, session, created, tier, claims, writes, turns, speech} = initial
    if (!threadId || threadId !== thread || !model || claims !== 0 || writes !== 0 ||
        (turns !== 1 && !(turns === 2 && initial.pending))) return stop('wrong coordinator or previous attempt')
    if (previous && (previous.session !== session || previous.model !== model)) return stop('call or model changed')
    const hasHChat = initial.hchatInstalled !== false && typeof tools.mcp__hchat__hchat_capabilities === 'function'
    if (!hasHChat && initial.hchatInstalled !== false) return stop('Hey Computer ownership unknown')
    const ops = hasHChat ? unpack(await tools.mcp__hchat__hchat_capabilities({})).operations : {}
    const call = await identity()
    const defaults = await preferences()
    const setup = await startup()
    const {state, target, expiresAtMs} = setup
    const policy = defaults.speed
    if (previous && (previous.policy !== policy || previous.call !== call)) return stop('preference changed')
    if (initial.setupStates.some(prior => prior !== state)) return stop('previous setup changed')
    if (state === 'pending') {
      if (previous || initial.pending) return stop('still pending after one recheck')
      return finish({status: 'pending', session, model, policy, call})
    }
    const independent = state === 'unavailable' || state === 'unconfirmed'
    if (!independent && !['ready', 'finished'].includes(state) && !(state === 'absent' && !hasHChat))
      return stop('unexpected setup state')
    if (independent && (target != null || expiresAtMs != null ||
        !initial.launch || initial.launch.pid !== call.split(':')[2] ||
        (state === 'unconfirmed' && initial.launch.inspectionRefused !== true)))
      return stop('no independent confirmation that setup ended safely')
    if (state === 'finished') return finish({status: 'finished', owner: 'Hey Computer', tier})
    if (!['fast', 'ultrafast', 'standard', 'preserve'].includes(policy)) return stop('unknown preference')
    if (policy === 'preserve' || policy === 'standard') return finish({status: 'preserved', policy, tier})
    if (tier === 'priority' || tier === 'ultrafast') return finish({status: 'already accelerated', tier})
    if (tier !== 'default' && tier !== null) return stop('unknown recorded tier')
    if (typeof tools.mcp__codex_app__set_thread_speed !== 'function') return stop('native speed control unavailable')

    // Ethan's “ultrafast if possible or fast” follows this model's current listing.
    // With no fresh listing, only a definitive native rejection permits fallback. — GPT-6.3 Astra
    const supported = initial.speedTiers
    let speed = policy === 'fast' || (supported && !supported.includes('ultrafast')) ? 'fast' : 'ultrafast'
    const delegated = state === 'ready'
    let remaining = {}
    if (delegated) {
      if (target?.model !== model || !['fast', 'ultrafast'].includes(target.speed) ||
          (policy === 'fast' && target.speed !== 'fast') ||
          (supported && !supported.includes(target.speed))) return stop('incompatible Hey Computer target')
      await guard()
      stage = 'claiming setup'
      finish({status: 'uncertain', stage})
      const grant = await hchat('voice.claimStartup', {call}, true)
      if (grant.state !== 'claimed' || grant.expiresAtMs !== expiresAtMs ||
          grant.target?.model !== model || grant.target?.speed !== target.speed ||
          grant.remaining?.speed !== target.speed) return stop('no confirmed speed grant')
      const {speed: grantedSpeed, ...otherFields} = grant.remaining
      speed = grantedSpeed
      remaining = otherFields
    }
    for (let attempt = 0; attempt < 2; attempt++) {
      if (supported && !supported.includes(speed)) return stop(speed + ' unsupported')
      stage = 'rechecking ' + speed
      await guard(delegated, attempt)
      stage = 'saving ' + speed
      finish({status: 'uncertain', stage})
      const result = await tools.mcp__codex_app__set_thread_speed({threadId, hostId: 'local', speed})
      if (result?.isError === true && result.content?.length === 1 &&
          result.content[0].text === 'The destination model does not advertise the requested speed "' + speed + '".') {
        if (delegated || speed !== 'ultrafast') return stop(speed + ' unsupported')
        speed = 'fast'
        continue
      }
      const saved = unpack(result)
      if (saved.threadId !== threadId || saved.hostId !== 'local' ||
          saved.speed !== speed || saved.serviceTier !== tiers[speed]) return stop('unverified ' + speed + ' receipt')
      return finish({status: 'saved', threadId, model, speed, serviceTier: saved.serviceTier,
                     fallback: attempt === 1, otherGrantedFields: remaining})
    }

    async function guard(claimed = false, rejected = 0) {
      const current = unpack(await tools.mcp__codex_app__read_thread({threadId, hostId: 'local', includeTurns: false})).thread
      if (current.id !== thread || current.hostId !== 'local' || current.createdAt !== created ||
          current.model !== model || current.kind !== 'codex' || current.status?.type !== 'active')
        throw Error('thread changed')
      if (('speed' in current && current.speed !== 'standard') ||
          ('serviceTier' in current && ![null, 'default'].includes(current.serviceTier)))
        throw Error('speed changed')
      const prefs = await preferences()
      if (prefs.speed !== policy || prefs.model !== defaults.model || prefs.reasoning !== defaults.reasoning)
        throw Error('preferences changed')
      if (!claimed) {
        const now = await startup()
        if (now.state !== state || now.expiresAtMs !== expiresAtMs ||
            now.target?.model !== target?.model || now.target?.speed !== target?.speed) throw Error('setup changed')
      }
      const check = await snapshot()
      if (check.thread !== thread || check.session !== session || check.created !== created ||
          check.model !== model || check.tier !== tier || check.speech !== speech || check.turns !== turns ||
          ![0, Number(claimed)].includes(check.claims) || ![0, rejected].includes(check.writes) ||
          check.hchatInstalled !== initial.hchatInstalled || check.setupStates.some(prior => prior !== state) ||
          JSON.stringify(check.speedTiers) !== JSON.stringify(supported) ||
          (independent && (check.launch?.pid !== initial.launch.pid ||
            check.launch?.outcome !== initial.launch.outcome ||
            check.launch?.inspectionRefused !== initial.launch.inspectionRefused))) throw Error('startup changed')
      if (await identity() !== call || (delegated && !(Number.isSafeInteger(expiresAtMs) && Date.now() < expiresAtMs)))
        throw Error('call changed or expired')
    }

    async function identity() {
      if (!hasHChat) return null
      const {status, call} = await hchat('voice.identity')
      const parts = call?.toLowerCase().split(':')
      if (status !== 'active' || parts?.length !== 3 || parts[0] !== thread ||
          parts[1] !== session || !/^[1-9]\d*$/.test(parts[2])) throw Error('wrong call')
      return call
    }
    async function preferences() {
      return hasHChat ? (await hchat('settings.read')).settings.voiceDefaults : {speed: 'ultrafast'}
    }
    async function startup() {
      return hasHChat ? hchat('voice.startup', {call}) : {state: 'absent'}
    }
    async function hchat(operation, args = {}, action = false) {
      const op = ops[operation]
      if (op?.kind !== (action ? 'action' : 'read') || !['available', 'conditional'].includes(op.availability))
        throw Error('unavailable ' + operation)
      const send = action ? tools.mcp__hchat__hchat_run : tools.mcp__hchat__hchat_read
      const {receipt, request} = unpack(await send({operation, arguments: args}))
      if (request.operation !== operation || !receipt.id || receipt.id !== request.id ||
          receipt.state !== 'confirmed') throw Error('uncertain ' + operation)
      return receipt.result
    }
  } catch (error) {
    return stop('unverified while ' + stage + ', do not retry')
  }

  async function snapshot() {
    const r = await tools.exec_command({cmd: 'python3 "$HOME/.codex/skills/voice-mode-skill/scripts/voice_startup.py"'})
    if (r.exit_code !== 0) throw Error('missing evidence')
    return JSON.parse(r.output)
  }
  function unpack(result) {
    if (result.isError) throw Error('native error')
    return result.structuredContent ?? JSON.parse(result.content[0].text)
  }
})
