"""
Утилиты для работы с мониторингом rate limiting Portals API
"""
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)


class RateLimitAnalyzer:
    """Анализатор статистики rate limiting"""
    
    @staticmethod
    def analyze_performance(stats: Dict) -> Dict:
        """Анализ производительности на основе статистики rate limiting"""
        analysis = {
            "timestamp": datetime.utcnow().isoformat(),
            "performance_score": 0,
            "recommendations": [],
            "risk_level": "low"
        }
        
        if not stats["total_429_errors"]:
            analysis["performance_score"] = 100
            analysis["recommendations"].append("✅ Система работает стабильно без 429 ошибок")
            return analysis
        
        # Анализируем количество запросов до 429 ошибки
        avg_requests = stats["avg_requests_before_429"]
        if avg_requests < 20:
            analysis["performance_score"] = 20
            analysis["risk_level"] = "high"
            analysis["recommendations"].extend([
                "🚨 Критически низкое количество запросов до 429 ошибки",
                "⚠️  Увеличить задержку между запросами до 4+ секунд",
                "⚠️  Рассмотреть возможность батчевой обработки запросов"
            ])
        elif avg_requests < 50:
            analysis["performance_score"] = 50
            analysis["risk_level"] = "medium"
            analysis["recommendations"].extend([
                "⚠️  Умеренное количество запросов до 429 ошибки",
                "⚠️  Увеличить задержку между запросами до 3+ секунд"
            ])
        elif avg_requests < 100:
            analysis["performance_score"] = 75
            analysis["risk_level"] = "low"
            analysis["recommendations"].append("✅ Хорошая производительность, можно оптимизировать")
        else:
            analysis["performance_score"] = 90
            analysis["risk_level"] = "low"
            analysis["recommendations"].append("✅ Отличная производительность")
        
        # Анализируем время восстановления
        avg_recovery = stats["avg_recovery_time"]
        if avg_recovery > 120:
            analysis["performance_score"] = max(analysis["performance_score"] - 20, 0)
            analysis["risk_level"] = "medium"
            analysis["recommendations"].append("⚠️  Долгое время восстановления после 429 ошибки")
        elif avg_recovery > 60:
            analysis["recommendations"].append("⚠️  Увеличить базовое время ожидания после 429 ошибки")
        
        # Анализируем частоту ошибок
        total_requests = stats["total_requests"]
        error_rate = (stats["total_429_errors"] / total_requests) * 100 if total_requests > 0 else 0
        
        if error_rate > 10:
            analysis["performance_score"] = max(analysis["performance_score"] - 30, 0)
            analysis["risk_level"] = "high"
            analysis["recommendations"].append(f"🚨 Высокий процент 429 ошибок: {error_rate:.1f}%")
        elif error_rate > 5:
            analysis["performance_score"] = max(analysis["performance_score"] - 15, 0)
            analysis["recommendations"].append(f"⚠️  Умеренный процент 429 ошибок: {error_rate:.1f}%")
        
        return analysis
    
    @staticmethod
    def generate_report(stats: Dict, analysis: Dict) -> str:
        """Генерация отчета по rate limiting"""
        report = []
        report.append("=" * 60)
        report.append("📊 ОТЧЕТ ПО RATE LIMITING PORTALS API")
        report.append("=" * 60)
        report.append(f"📅 Дата: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        report.append("")
        
        # Статистика
        report.append("📈 СТАТИСТИКА:")
        report.append(f"   • Всего запросов: {stats['total_requests']}")
        report.append(f"   • Всего 429 ошибок: {stats['total_429_errors']}")
        report.append(f"   • Среднее количество запросов до 429: {stats['avg_requests_before_429']:.1f}")
        report.append(f"   • Среднее время восстановления: {stats['avg_recovery_time']:.1f} сек")
        
        if stats["requests_before_429_history"]:
            report.append(f"   • История запросов до 429: {stats['requests_before_429_history'][-5:]}")  # Последние 5
        
        report.append("")
        
        # Анализ производительности
        report.append("🔍 АНАЛИЗ ПРОИЗВОДИТЕЛЬНОСТИ:")
        report.append(f"   • Оценка производительности: {analysis['performance_score']}/100")
        report.append(f"   • Уровень риска: {analysis['risk_level'].upper()}")
        report.append("")
        
        # Рекомендации
        report.append("💡 РЕКОМЕНДАЦИИ:")
        for rec in analysis["recommendations"]:
            report.append(f"   {rec}")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    @staticmethod
    def export_stats_to_json(stats: Dict, filename: Optional[str] = None) -> str:
        """Экспорт статистики в JSON файл"""
        if not filename:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"rate_limiting_stats_{timestamp}.json"
        
        export_data = {
            "export_timestamp": datetime.utcnow().isoformat(),
            "stats": stats,
            "analysis": RateLimitAnalyzer.analyze_performance(stats)
        }
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            logger.info(f"✅ Статистика экспортирована в файл: {filename}")
            return filename
        except Exception as e:
            logger.error(f"❌ Ошибка экспорта статистики: {e}")
            return ""


class RateLimitPredictor:
    """Предиктор для прогнозирования rate limiting"""
    
    def __init__(self):
        self.history = []
        self.prediction_window = 100  # Окно для предсказания
        
    def add_data_point(self, requests_before_429: int, recovery_time: float):
        """Добавить точку данных для анализа"""
        self.history.append({
            "timestamp": time.time(),
            "requests_before_429": requests_before_429,
            "recovery_time": recovery_time
        })
        
        # Ограничиваем историю
        if len(self.history) > self.prediction_window:
            self.history.pop(0)
    
    def predict_next_429(self, current_requests: int) -> Dict:
        """Предсказать, когда произойдет следующая 429 ошибка"""
        if len(self.history) < 3:
            return {
                "confidence": "low",
                "predicted_requests": 50,  # Значение по умолчанию
                "message": "Недостаточно данных для предсказания"
            }
        
        # Простое предсказание на основе среднего
        recent_requests = [h["requests_before_429"] for h in self.history[-10:]]  # Последние 10
        avg_prediction = sum(recent_requests) / len(recent_requests)
        
        # Вычисляем уверенность на основе вариативности
        variance = sum((x - avg_prediction) ** 2 for x in recent_requests) / len(recent_requests)
        confidence = max(0, 100 - (variance / 10))  # Чем меньше вариативность, тем выше уверенность
        
        remaining_requests = max(0, avg_prediction - current_requests)
        
        if remaining_requests <= 0:
            confidence = 90
            message = "⚠️  Высокая вероятность 429 ошибки в ближайшее время"
        elif remaining_requests < 10:
            confidence = 80
            message = "⚠️  Возможна 429 ошибка в ближайшие несколько запросов"
        elif remaining_requests < 30:
            confidence = 60
            message = "⚠️  Умеренный риск 429 ошибки"
        else:
            confidence = 40
            message = "✅ Низкий риск 429 ошибки"
        
        return {
            "confidence": f"{confidence:.0f}%",
            "predicted_requests": int(avg_prediction),
            "remaining_requests": int(remaining_requests),
            "message": message,
            "based_on_samples": len(recent_requests)
        }
    
    def get_trend_analysis(self) -> Dict:
        """Анализ тренда rate limiting"""
        if len(self.history) < 5:
            return {"message": "Недостаточно данных для анализа тренда"}
        
        # Анализируем тренд по времени
        recent = self.history[-10:]
        older = self.history[-20:-10] if len(self.history) >= 20 else self.history[:-10]
        
        if not older:
            return {"message": "Недостаточно исторических данных"}
        
        recent_avg = sum(h["requests_before_429"] for h in recent) / len(recent)
        older_avg = sum(h["requests_before_429"] for h in older) / len(older)
        
        trend = recent_avg - older_avg
        trend_percent = (trend / older_avg * 100) if older_avg > 0 else 0
        
        if trend > 10:
            trend_direction = "📈 Улучшение"
            trend_message = f"Производительность улучшается на {trend_percent:.1f}%"
        elif trend < -10:
            trend_direction = "📉 Ухудшение"
            trend_message = f"Производительность ухудшается на {abs(trend_percent):.1f}%"
        else:
            trend_direction = "➡️  Стабильно"
            trend_message = "Производительность остается стабильной"
        
        return {
            "trend_direction": trend_direction,
            "trend_message": trend_message,
            "recent_average": recent_avg,
            "older_average": older_avg,
            "change": trend,
            "change_percent": trend_percent
        }


# Глобальные экземпляры
rate_limit_analyzer = RateLimitAnalyzer()
rate_limit_predictor = RateLimitPredictor()
