import Logo from './Logo';

export default function Footer() {
  return (
    <footer className="bg-navy text-white pt-6 py-12" id="footer">
      <div className="max-w-7xl mx-auto px-6 md:px-12 text-center space-y-6">
        <div className="flex items-center justify-center gap-2">
          <Logo size={24} />
          <span className="uppercase tracking-widest font-dela">Полярная звезда</span>
        </div>

        <p className="text-sm uppercase tracking-widest text-white/80">
          ПОЛЯРНАЯ ЗВЕЗДА · Контакты · Социальные сети
        </p>

        <div className="flex flex-wrap justify-center gap-6 text-xs text-white/60">
          <a href="#about" className="hover:text-gold">О сети</a>
          <a href="#hotels" className="hover:text-gold">Правила проживания</a>
          <a href="#booking" className="hover:text-gold">Прямой тариф</a>
          <a href="#footer" className="hover:text-gold">Политика конфиденциальности</a>
        </div>

        <p className="text-xs text-white/40 pt-4 border-t border-white/10">
          © 2026 Полярная звезда. Все права защищены :D
        </p>
      </div>
    </footer>
  );
}