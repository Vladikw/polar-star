const points = [
  {
    icon: 'event_available',
    title: 'Бронируйте онлайн или на стойке',
    text: 'Выберите даты, отель и номер на сайте за пару минут. Если удобнее поговорить с человеком, администратор в любом из наших отелей оформит бронь вместе с вами.',
  },
  {
    icon: 'hub',
    title: 'Один адрес, три отеля',
    text: 'Администратор видит свободные номера всей сети. Даже если вы пришли в один отель, мы найдём место в другом.',
  },
  {
    icon: 'groups',
    title: 'Приезжайте компанией',
    text: 'Несколько номеров одной заявкой, в том числе в разных отелях. Всей группе без лишней суеты.',
  },
  {
    icon: 'map',
    title: 'Выберите номер по плану этажа',
    text: 'Схема каждого этажа покажет, где расположен номер и какие свободны на ваши даты, и поможет выбрать тот, что по душе.',
  },
];

export default function AboutSection() {
  return (
    <section className="bg-mist py-20" id="about">
      <div className="max-w-7xl mx-auto px-6 md:px-12">
        <div className="mb-14">
          <span className="text-xs uppercase tracking-widest text-fjord">О нас</span>
          <h2 className="text-3xl md:text-4xl font-semibold text-navy mt-2 mb-5 font-dela">
            Сеть мини-отелей «Полярная звезда»
          </h2>
          <p className="text-navy leading-relaxed">
            «Полярная звезда» объединяет три мини-отеля, расположенные в разных районах.
            Мы хотим, чтобы поиск и бронирование номера занимали несколько минут, а
            проживание оставляло только хорошие впечатления.
          </p>
        </div>

        <div className="grid gap-6">
          {points.map((p, i) => (
            <div
              key={p.title}
              style={{ marginLeft: `${i * 4}%` }}
              className="flex flex-col md:flex-row items-center gap-6 md:gap-10 bg-white/60 rounded-2xl p-6 md:p-8 border border-fjord/20"
            >
              <div className="flex items-center gap-4 md:w-56 shrink-0 justify-center">
                <span className="font-dela text-5xl text-fjord/30">
                  {String(i + 1).padStart(2, '0')}
                </span>
                <div className="w-14 h-14 rounded-full bg-fjord/15 flex items-center justify-center text-fjord">
                  <span className="material-symbols-outlined text-3xl">{p.icon}</span>
                </div>
              </div>

              <div className="flex-1">
                <h3 className="text-xl font-semibold text-navy mb-2 font-dela">{p.title}</h3>
                <p className="text-muted leading-relaxed">{p.text}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}