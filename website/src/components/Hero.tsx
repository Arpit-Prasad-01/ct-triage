import BrainCanvas from './BrainCanvas'

export default function Hero() {
  return (
    <section className="relative h-[70vh] min-h-[420px] w-full overflow-hidden border-b border-blue-500/20">
      <div className="absolute inset-0">
        <BrainCanvas />
      </div>
      <div className="pointer-events-none relative z-10 mx-auto flex h-full max-w-5xl flex-col justify-center px-6">
        <p className="text-sm uppercase tracking-widest text-blue-300/80">Team Tensor, GLA University</p>
        <h2 className="mt-3 text-5xl font-semibold leading-tight md:text-7xl">
          Head CT triage,<br />explained.
        </h2>
        <p className="mt-4 max-w-md text-blue-200/80">
          Offline, explainable decision-support research prototype. Not a medical device.
        </p>
        <a href="#analyze" className="pointer-events-auto mt-6 w-fit rounded-full bg-blue-500 px-6 py-2 text-sm font-medium text-white hover:bg-blue-400">
          Try the demo
        </a>
      </div>
    </section>
  )
}