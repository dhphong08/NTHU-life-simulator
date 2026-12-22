"""
NTHU Life Simulator 3D - Title & Achievement Evaluation System
Evaluates end-game player statistics and assigns the earned titles/badges.

The thresholds that count things over the whole semester (hours, sessions, meals, trips) were set for the full
90-day semester; per_semester() scales them to the length in nthu/config.py.
"""

from dataclasses import dataclass
from typing import Callable, Dict, List

from .config import per_semester, START_MONEY


@dataclass
class PlayerStats:
    """All cumulative end-game stats for a playthrough of the semester."""

    # Academic stats
    gpa: float = 4.0
    courses_taken: int = 0
    courses_failed: int = 0  # Courses that ended below C- (PASS_SCORE)
    lab_assignments_completed: int = 0  # Classes attended in the Delta Building (its labs)
    on_time_submission_rate: float = 1.0  # 0.0 to 1.0: share of the study points earned BEFORE the cramming days before each exam
    library_night_hours: int = 0  # Hours spent at the library at night

    # Lifestyle & Wellness stats
    sleep_hours_avg: float = 7.5
    gym_sessions: int = 0  # Basketball Club practices (the club meets every 3 days)
    burnout_count: int = 0
    mental_clarity_avg: float = 85.0  # 0 to 100

    # Economics & Exploration
    convenience_store_deals: int = 0  # Meals bought at 7-Eleven or FamilyMart (the cheapest food on campus)
    budget_saved_ntd: int = 0  # NTD left at the end
    campus_events_attended: int = 0
    off_campus_trips: int = 0


@dataclass
class Title:
    """An unlockable title/badge."""

    title_id: str
    name: str
    rarity: str  # "Legendary", "Epic", "Rare", "Common"
    description: str
    priority: int  # Higher priority titles take precedence as the primary title
    condition: Callable[[PlayerStats], bool]


class TitleEvaluator:
    """Evaluates player statistics against the predefined title conditions."""

    def __init__(self) -> None:
        self.titles: List[Title] = []
        self._register_default_titles()

    def register_title(self, title: Title) -> None:
        self.titles.append(title)
        self.titles.sort(key=lambda t: t.priority, reverse=True)

    def _register_default_titles(self) -> None:
        # failing courses comes before everything else: no "champion" title for a semester that has to be repeated
        self.register_title(
            Title(
                title_id="fifth_year",
                name="Fifth-Year Senior (Yan Bi)",
                rarity="Common",
                description="Failed half of the courses or more: see you again next year.",
                priority=300,
                condition=lambda s: s.courses_taken > 0 and s.courses_failed * 2 >= s.courses_taken,
            )
        )
        self.register_title(
            Title(
                title_id="academic_warning",
                name="On Academic Warning",
                rarity="Common",
                description="Made it through the semester - minus a course or two that will have to be retaken.",
                priority=250,
                condition=lambda s: s.courses_failed > 0,
            )
        )
        self.register_title(
            Title(
                title_id="ultimate_balancer",
                name="Master of Balance",
                rarity="Legendary",
                description=(
                    "Achieved academic excellence while maintaining top-tier physical fitness, "
                    "mental clarity, and stress-free living across the whole semester."
                ),
                priority=100,
                condition=lambda s: (
                    s.gpa >= 3.8
                    and s.gym_sessions >= per_semester(15)
                    and s.burnout_count == 0
                    and s.sleep_hours_avg >= 6.5
                ),
            )
        )
        self.register_title(
            Title(
                title_id="macronix_scholar",
                name="Library Legend",
                rarity="Epic",
                description=(
                    "Spent countless late-night hours studying at the library, "
                    "turning late shifts into exceptional academic performance."
                ),
                priority=80,
                condition=lambda s: s.library_night_hours >= per_semester(50) and s.gpa >= 3.6,
            )
        )
        self.register_title(
            Title(
                title_id="delta_hardware_architect",
                name="Delta Building Hardware Specialist",
                rarity="Epic",
                description="Mastered digital hardware design and lab practicals with flawless execution.",
                priority=80,
                condition=lambda s: s.lab_assignments_completed >= per_semester(60) and s.gpa >= 3.7,
            )
        )
        self.register_title(
            Title(
                title_id="clutch_master",
                name="Clutch Deadline Legend",
                rarity="Rare",
                description="Consistently delivered high-grade work right before the clock ran out.",
                priority=75,
                # (studying evenly puts ~15-20% of the work in the CRAM_DAYS before an exam: at least 35% there is cramming)
                condition=lambda s: s.on_time_submission_rate <= 0.65 and s.gpa >= 3.5,
            )
        )
        self.register_title(
            Title(
                title_id="discount_champion",
                name="Smart Saver Champion",
                rarity="Rare",
                description="Mastered smart budgeting, maximizing savings effortlessly.",
                priority=60,
                # (money: what you started with + 15,000 NTD over the full semester - you end with about the start)
                condition=lambda s: (s.convenience_store_deals >= per_semester(35)
                                     or s.budget_saved_ntd >= START_MONEY + per_semester(15000, 1000)),
            )
        )
        self.register_title(
            Title(
                title_id="campus_athlete",
                name="Campus Fitness Champion",
                rarity="Rare",
                description="Maintained an unflinching workout routine, turning physical resilience into daily strength.",
                priority=60,
                condition=lambda s: s.gym_sessions >= per_semester(20) and s.burnout_count == 0,
            )
        )
        self.register_title(
            Title(
                title_id="city_explorer",
                name="Hsinchu City Explorer",
                rarity="Rare",
                description="Explored city landmarks and off-campus routes, keeping stress low through active exploration.",
                priority=55,
                condition=lambda s: s.off_campus_trips >= per_semester(15) and s.campus_events_attended >= per_semester(10),
            )
        )
        self.register_title(
            Title(
                title_id="caffeine_powered",
                name="Caffeine Engine",
                rarity="Common",
                description="Fueled by high focus and late-night determination, surviving heavy workloads with energy to spare.",
                priority=40,
                condition=lambda s: s.sleep_hours_avg < 5.5 and s.gpa >= 3.2,
            )
        )
        self.register_title(
            Title(
                title_id="restful_scholar",
                name="Snooze Master",
                rarity="Common",
                description="Prioritized healthy sleep hygiene above all else, ensuring maximum rest every single night.",
                priority=35,
                condition=lambda s: s.sleep_hours_avg >= 8.5,
            )
        )
        self.register_title(
            Title(
                title_id="steady_student",
                name="Dedicated NTHU Scholar",
                rarity="Common",
                description="Successfully navigated a semester of university life with steady dedication.",
                priority=0,
                condition=lambda s: True,
            )
        )

    def evaluate(self, stats: PlayerStats) -> Dict[str, object]:
        """Returns the primary title and every unlocked title for these stats."""
        unlocked_titles = [t for t in self.titles if t.condition(stats)]
        primary_title = unlocked_titles[0] if unlocked_titles else self.titles[-1]
        return {
            "primary_title": primary_title.name,
            "rarity": primary_title.rarity,
            "primary_description": primary_title.description,
            "all_unlocked_titles": [t.name for t in unlocked_titles],
            "total_unlocked_count": len(unlocked_titles),
        }
