-- 1. Проверяем, что реально лежит в БД
SELECT id, title, image_urls FROM room_types ORDER BY id;

-- 2. Если у «Комфорт» или «Люкс» пусто/неверно — проставляем пути
UPDATE room_types SET image_urls = ARRAY[
  '/images/rooms/standard/1.webp',
  '/images/rooms/standard/2.webp',
  '/images/rooms/standard/3.webp',
  '/images/rooms/standard/4.webp'
] WHERE title = 'Стандарт';

UPDATE room_types SET image_urls = ARRAY[
  '/images/rooms/comfort/1.webp',
  '/images/rooms/comfort/2.webp',
  '/images/rooms/comfort/3.webp'
] WHERE title = 'Комфорт';

UPDATE room_types SET image_urls = ARRAY[
  '/images/rooms/lux/1.webp',
  '/images/rooms/lux/2.webp',
  '/images/rooms/lux/3.webp'
] WHERE title = 'Люкс';

-- 3. Итог
SELECT id, title, image_urls FROM room_types ORDER BY id;
