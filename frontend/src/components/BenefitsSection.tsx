const items = [
  {
    icon: 'king_bed',
    title: 'Уютные номера',
    text: 'Эргономичная мебель из массива дерева, премиальный текстиль, панорамные виды и регулируемый микроклимат.',
  },
  {
    icon: 'event_available',
    title: 'Удобное бронирование',
    text: 'Моментальное подтверждение заезда, гибкие правила отмены и персональный консьерж 24/7.',
  },
  {
    icon: 'location_on',
    title: 'Три отеля',
    text: 'Три живописные северные локации: снежные склоны Хибин, дикое побережье Баренцева моря и тишина озерного края.',
  },
];

export default function BenefitsSection() {
  return (
    <section className="bg-mist py-20" id="about">
      <div className="max-w-7xl mx-auto px-6 md:px-12 text-center">
        <span className="text-xs uppercase tracking-widest text-fjord">Наши стандарты</span>
        <h2 className="text-3xl md:text-4xl font-semibold text-navy mt-2 mb-14 font-dela">
          Почему выбирают нас
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
          {items.map((item) => (
            <div key={item.title} className="bg-white/60 rounded-2xl p-6 border border-fjord/20">
              <div className="w-14 h-14 rounded-full bg-fjord/15 flex items-center justify-center text-fjord mx-auto mb-4">
                <span className="material-symbols-outlined text-2xl">{item.icon}</span>
              </div>
              <h3 className="font-semibold text-navy mb-2 font-dela">{item.title}</h3>
              <p className="text-sm text-muted">{item.text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}