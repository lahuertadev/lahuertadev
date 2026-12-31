import { addDays, formatDate, formatDateTime, formatRelativeTime } from './date';

test('formatDate muestra la fecha como dd-mm-aaaa por defecto', () => {
  expect(formatDate('2026-11-05')).toBe('05-11-2026');
  expect(formatDate('2026-11-05T10:30:00Z')).toBe('05-11-2026');
});

test('formatDate usa el separador indicado', () => {
  expect(formatDate('2026-11-05', '/')).toBe('05/11/2026');
});

test('formatDate devuelve null sin fecha', () => {
  expect(formatDate(null)).toBeNull();
});

describe('addDays', () => {
  test('suma días corridos dentro del mes', () => {
    expect(addDays('2026-11-01', 30)).toBe('2026-12-01');
  });

  test('cruza febrero sin casos especiales', () => {
    expect(addDays('2026-01-30', 30)).toBe('2026-03-01');
    expect(addDays('2026-02-15', 30)).toBe('2026-03-17');
    expect(addDays('2028-01-30', 30)).toBe('2028-02-29');
  });

  test('cruza el año', () => {
    expect(addDays('2026-12-15', 30)).toBe('2027-01-14');
  });

  test('sin fecha devuelve null', () => {
    expect(addDays(null, 30)).toBeNull();
  });
});

describe('formatDateTime', () => {
  test('muestra la fecha y la hora locales como dd/mm/aaaa hh:mm', () => {
    const iso = '2026-12-07T09:05:00';
    expect(formatDateTime(iso)).toBe('07/12/2026 09:05');
  });

  test('pasa un instante con zona a la hora local', () => {
    const iso = '2026-12-17T21:42:00Z';
    const local = new Date(iso);
    const pad = (n) => String(n).padStart(2, '0');
    expect(formatDateTime(iso)).toBe(
      `${pad(local.getDate())}/${pad(local.getMonth() + 1)}/${local.getFullYear()} ${pad(local.getHours())}:${pad(local.getMinutes())}`,
    );
  });

  test('sin fecha o con una fecha inválida devuelve null', () => {
    expect(formatDateTime(null)).toBeNull();
    expect(formatDateTime('no es fecha')).toBeNull();
  });
});

describe('formatRelativeTime', () => {
  const now = new Date('2026-12-30T15:00:00-03:00');
  const ago = (milliseconds) => new Date(now.getTime() - milliseconds).toISOString();
  const MINUTE = 60 * 1000;
  const HOUR = 60 * MINUTE;
  const DAY = 24 * HOUR;

  test('menos de un minuto es "hace un momento"', () => {
    expect(formatRelativeTime(ago(0), now)).toBe('hace un momento');
    expect(formatRelativeTime(ago(59 * 1000), now)).toBe('hace un momento');
  });

  test('menos de una hora se cuenta en minutos', () => {
    expect(formatRelativeTime(ago(MINUTE), now)).toBe('hace 1 minuto');
    expect(formatRelativeTime(ago(5 * MINUTE), now)).toBe('hace 5 minutos');
    expect(formatRelativeTime(ago(59 * MINUTE), now)).toBe('hace 59 minutos');
  });

  test('menos de un día se cuenta en horas', () => {
    expect(formatRelativeTime(ago(HOUR), now)).toBe('hace 1 hora');
    expect(formatRelativeTime(ago(3 * HOUR + 40 * MINUTE), now)).toBe('hace 3 horas');
    expect(formatRelativeTime(ago(23 * HOUR + 59 * MINUTE), now)).toBe('hace 23 horas');
  });

  test('desde un día se cuenta en días', () => {
    expect(formatRelativeTime(ago(DAY), now)).toBe('hace 1 día');
    expect(formatRelativeTime(ago(2 * DAY + 5 * HOUR), now)).toBe('hace 2 días');
    expect(formatRelativeTime(ago(45 * DAY), now)).toBe('hace 45 días');
  });

  test('toma la zona horaria del instante del backend', () => {
    expect(formatRelativeTime('2026-12-30T14:30:00-03:00', now)).toBe('hace 30 minutos');
  });

  test('un instante en el futuro (reloj desfasado) es "hace un momento"', () => {
    expect(formatRelativeTime(new Date(now.getTime() + 2 * MINUTE).toISOString(), now)).toBe('hace un momento');
  });

  test('sin fecha o con una fecha inválida devuelve null', () => {
    expect(formatRelativeTime(null, now)).toBeNull();
    expect(formatRelativeTime('no es fecha', now)).toBeNull();
  });
});
