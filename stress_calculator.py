import time
import math
from collections import deque
from typing import Optional


class StressCalculator:
    """
    Stress Index Calculator (based on heart rate data)

    Algorithm overview (computed locally to protect privacy):
    1. Continuously record the most recent N heart rate samples with their timestamps
    2. Compute heart rate variability (HRV): the standard deviation of consecutive
       heart rate differences
    3. Combine the degree to which heart rate deviates from the resting baseline to
       derive a composite stress index
    4. Output an integer score from 0 to 100; the higher the score, the greater the stress
    """

    def __init__(self, window_size: int = 30, resting_hr: int = 70):
        self.window_size = window_size
        self.resting_hr = resting_hr
        self._timestamps: deque = deque(maxlen=window_size)
        self._heart_rates: deque = deque(maxlen=window_size)

    def reset(self):
        self._timestamps.clear()
        self._heart_rates.clear()

    def add_heart_rate(self, hr: int) -> int:
        """Add a new heart rate sample and return the current stress index (0~100)"""
        now = time.time()
        self._timestamps.append(now)
        self._heart_rates.append(hr)
        return self.calculate()

    def calculate(self) -> int:
        """Compute the stress index based on the current data window"""
        if len(self._heart_rates) < 3:
            # When data is insufficient, estimate using only heart rate deviation from baseline
            if not self._heart_rates:
                return 0
            avg_hr = sum(self._heart_rates) / len(self._heart_rates)
            return self._hr_baseline_score(avg_hr)

        hrs = list(self._heart_rates)

        # 1. Score for average heart rate deviation from the resting value (0~60)
        avg_hr = sum(hrs) / len(hrs)
        baseline_score = self._hr_baseline_score(avg_hr)

        # 2. Heart rate variability score (0~40): higher fluctuation means higher stress
        # Use the standard deviation of consecutive differences
        diffs = [abs(hrs[i] - hrs[i - 1]) for i in range(1, len(hrs))]
        if len(diffs) >= 2:
            mean_diff = sum(diffs) / len(diffs)
            variance = sum((d - mean_diff) ** 2 for d in diffs) / len(diffs)
            std_diff = math.sqrt(variance)
        else:
            std_diff = abs(hrs[0] - hrs[-1]) if len(hrs) >= 2 else 0

        # Map the standard deviation to 0~40
        # std=0 -> 0, std>=8 -> 40, linear mapping
        hrv_score = min(40, int((std_diff / 8.0) * 40))

        total = baseline_score + hrv_score
        total = min(100, max(0, total))

        # If the heart rate is exceptionally high, raise the score directly
        if avg_hr >= 140:
            total = max(total, 75)
        if avg_hr >= 170:
            total = max(total, 90)

        return int(total)

    def _hr_baseline_score(self, avg_hr: float) -> int:
        """
        Map the deviation of heart rate from the resting value to a 0~60 score.
        Low score near resting level; the higher the heart rate, the higher the score.
        """
        deviation = avg_hr - self.resting_hr
        if deviation <= 0:
            # Below resting: low stress (0~5)
            return max(0, int(5 + deviation / 5.0))
        elif deviation <= 15:
            # Mild increase: 5~25
            return int(5 + (deviation / 15.0) * 20)
        elif deviation <= 40:
            # Moderate increase: 25~50
            return int(25 + ((deviation - 15) / 25.0) * 25)
        else:
            # Severe increase: 50~60
            return min(60, int(50 + ((deviation - 40) / 30.0) * 10))
