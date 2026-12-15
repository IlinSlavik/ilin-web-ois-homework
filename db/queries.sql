-- 1. Все клубы и число опубликованных мероприятий, включая клубы без афиши.
SELECT c.name, COUNT(e.id)::integer AS published
FROM clubs c
LEFT JOIN events e
    ON e.club_id = c.id
   AND e.status = 'published'
GROUP BY c.id, c.name
ORDER BY published DESC, c.name;

-- 2. Каждый организатор и список его клубов в алфавитном порядке.
SELECT u.full_name,
       COALESCE(string_agg(c.name, ', ' ORDER BY c.name), '') AS clubs
FROM users u
LEFT JOIN club_organizers co ON co.user_id = u.id
LEFT JOIN clubs c ON c.id = co.club_id
WHERE u.role = 'organizer'
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

-- 3. Студенты с двумя и более активными записями на мероприятия.
SELECT u.full_name, COUNT(r.id)::integer AS count
FROM users u
JOIN registrations r ON r.user_id = u.id
WHERE u.role = 'student'
  AND r.status = 'active'
GROUP BY u.id, u.full_name
HAVING COUNT(r.id) >= 2
ORDER BY u.full_name;

-- 4. Часы занятости аудиторий в ноябре 2026 года для мероприятий на модерации и опубликованных.
-- Интервалы, пересекающие границы месяца, обрезаются до границ ноября.
WITH bounds AS (
    SELECT timestamptz '2026-11-01 00:00:00+07' AS month_start,
           timestamptz '2026-12-01 00:00:00+07' AS month_end
)
SELECT r.name,
       ROUND(COALESCE(SUM(
           CASE WHEN e.id IS NULL THEN NULL ELSE
               EXTRACT(EPOCH FROM (
                   LEAST(e.ends_at, b.month_end) - GREATEST(e.starts_at, b.month_start)
               )) / 3600.0
           END
       ), 0)::numeric, 2) AS hours
FROM rooms r
CROSS JOIN bounds b
LEFT JOIN events e
    ON e.room_id = r.id
   AND e.status IN ('pending', 'published')
   AND e.starts_at < b.month_end
   AND e.ends_at > b.month_start
GROUP BY r.id, r.name
ORDER BY r.id;

-- 5. Все мероприятия с тегом IT в порядке времени начала.
SELECT e.title, e.starts_at
FROM events e
JOIN event_tags et ON et.event_id = e.id
JOIN tags t ON t.id = et.tag_id
WHERE t.name = 'IT'
ORDER BY e.starts_at;
