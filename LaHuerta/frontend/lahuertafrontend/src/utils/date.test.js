import { addDays, formatDate, formatDateTime } from './date';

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
