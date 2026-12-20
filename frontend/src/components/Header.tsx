import Logo from './Logo';

export default function Header() {
  return (
    <header className="relative h-[750px] overflow-hidden bg-navy">
      <div
        className="absolute inset-0 bg-cover bg-center"
        style={{
          backgroundImage:
            'url("https://lh3.googleusercontent.com/aida-public/AB6AXuDB70sH30dIgEmXQT8lr489NTrJ_hHO7CRpnesy_fvuMs1dC-ODObye5tlqgjb1j1CQN7XyV-uzMKaR52w4is4SnmRNziMiRTWS2kbQOfbuuBcXkllRr0fyU3e6q5VkVi8zOEJM_NFo8VpAMVzOsPmy4a0rhK-cf4hofzxlVykizEhsdB2569yLa-zLtSXHpPocb37TykjEtNlOt3067h_viHg7LLy6QbsUb5aY1Ks")',
        }}
      />
      <div className="absolute inset-0 bg-gradient-to-b from-navy/70 via-navy/30 to-navy/80" />

      <div className="relative z-10 max-w-7xl mx-auto px-6 md:px-12 pt-8 flex justify-between items-center text-white">
        <div className="flex items-center gap-3">
          <Logo size={28} />
          <span className="uppercase tracking-widest font-bold font-dela">
            ПОЛЯРНАЯ ЗВЕЗДА
          </span>
        </div>
        <nav className="hidden md:flex gap-8 text-sm uppercase tracking-wider text-white/85">
          <a className="hover:text-gold" href="#hotels">отели</a>
          <a className="hover:text-gold" href="#booking">бронь</a>
          <a className="hover:text-gold" href="#about">о нас</a>
          <a className="hover:text-gold" href="#footer">контакты</a>
        </nav>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 md:px-12 h-full flex flex-col justify-center pb-24">
        <p className="text-sm uppercase tracking-widest text-gold mb-4">
          Сеть мини-отелей на Севере
        </p>
        <h1 className="text-4xl md:text-6xl font-light tracking-tight text-white max-w-2xl font-dela">
          Ваш уютный отдых на Севере
        </h1>
      </div>
    </header>
  );
}