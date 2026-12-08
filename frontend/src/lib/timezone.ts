// Formats an event's start time in the event's own chosen timezone (AC-019):
// the date and start time are read the same way by the organiser and by any
// guest, regardless of the device's local timezone.

type PartsStyle = "long" | "short";

function partsFor(
  isoUtc: string,
  timeZone: string,
  weekdayStyle: PartsStyle,
  monthStyle: PartsStyle,
) {
  const date = new Date(isoUtc);
  const dtf = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    weekday: weekdayStyle,
    day: "2-digit",
    month: monthStyle,
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZoneName: "short",
  });
  const parts = dtf.formatToParts(date);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "";
  return {
    weekday: get("weekday"),
    day: get("day"),
    month: get("month"),
    year: get("year"),
    hour: get("hour"),
    minute: get("minute"),
    tzName: get("timeZoneName"),
  };
}

/** The long form used on the dashboard and the public page, e.g. "Saturday 19 December 2026", "19:30", "GMT". */
export function formatEventDateLong(isoUtc: string, timeZone: string) {
  const p = partsFor(isoUtc, timeZone, "long", "long");
  return {
    dateLong: `${p.weekday} ${Number(p.day)} ${p.month} ${p.year}`,
    time: `${p.hour}:${p.minute}`,
    tzName: p.tzName,
    weekday: p.weekday,
    day: p.day,
    monthYear: `${p.month} ${p.year}`,
  };
}

/** The compact form used on the events list, e.g. "Thu 11 Dec 2026, 19:30 GMT". */
export function formatEventWhenShort(isoUtc: string, timeZone: string) {
  const p = partsFor(isoUtc, timeZone, "short", "short");
  return `${p.weekday} ${p.day} ${p.month} ${p.year}, ${p.hour}:${p.minute} ${p.tzName}`;
}
