/** the sound of a movement: five beats a second, tick and tock slightly apart, made here with no recording */
export class Beat {
  on = false; private c?: AudioContext; private out?: GainNode; private next = 0; private n = 0; private t = 0
  toggle() {
    this.on = !this.on
    if (!this.c) { this.c = new AudioContext(); this.out = this.c.createGain(); this.out.gain.value = 0; this.out.connect(this.c.destination) }
    this.c.resume(); this.out!.gain.setTargetAtTime(this.on ? .5 : 0, this.c.currentTime, .06); clearInterval(this.t)
    if (this.on) { this.next = this.c.currentTime + .05 + (.2 - Date.now() % 200 / 1000); this.n = 0; this.t = window.setInterval(() => this.fill(), 60) }
  }
  hush(h: boolean) { if (this.c && this.on) h ? this.c.suspend() : this.c.resume().then(() => { this.next = this.c!.currentTime + .2 - Date.now() % 200 / 1000 }) }
  private fill() { const c = this.c!; if (c.state !== 'running') return; while (this.next < c.currentTime + .25) { this.strike(this.next, this.n++ % 2); this.next += .2 } }
  private strike(t: number, tock: number) { // three small knocks inside each beat: unlock, impulse, drop
    for (const [d, a, f] of [[0, .35, 5200], [.0055, .22, 3900], [.0125, 1, tock ? 2900 : 3350]]) { this.knock(t + d, a * .5, f, .012); this.knock(t + d, a * .22, f * .31, .03) }
  }
  private knock(t: number, a: number, f: number, len: number) {
    const c = this.c!, s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.noise ??= this.hiss(c); b.type = 'bandpass'; b.frequency.value = f; b.Q.value = 5; g.gain.setValueAtTime(a * 2, t); g.gain.exponentialRampToValueAtTime(.0005, t + len); s.connect(b).connect(g).connect(this.out!); s.start(t, Math.random() * .4, len + .01)
  }
  private noise?: AudioBuffer
  private hiss(c: AudioContext) { const b = c.createBuffer(1, c.sampleRate / 2, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b }
}
