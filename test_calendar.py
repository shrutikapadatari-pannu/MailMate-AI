
from calendar_reader import get_upcoming_events, detect_conflicts

print("\n===== MAILMATE AI - GOOGLE CALENDAR TEST =====")

try:
    meetings = get_upcoming_events(max_results=20)

    print("\nGoogle Calendar connected successfully!")
    print(f"Upcoming meetings found: {len(meetings)}")

    if meetings:
        print("\n--- UPCOMING MEETINGS ---")

        for number, meeting in enumerate(meetings, start=1):
            print(f"\n{number}. {meeting['summary']}")
            print(f"   Start: {meeting['start']}")
            print(f"   End: {meeting['end']}")
            print(f"   Location: {meeting['location']}")
    else:
        print("\nNo upcoming meetings found.")

    conflicts = detect_conflicts(meetings)

    print(f"\nScheduling conflicts found: {len(conflicts)}")

    for conflict in conflicts:
        print(
            f"Conflict: {conflict['meeting_1']} "
            f"overlaps with {conflict['meeting_2']}"
        )

except Exception as error:
    print("\nCalendar connection failed.")
    print("Error:", error)
