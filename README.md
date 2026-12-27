# Advanced Procurement Process Mining Demo

این پروژه یک نمونه آزمایشی مستقل برای کشف فرایند و ساخت BPMN پیشرفته است.

## خروجی‌ها
- `data/output/procurement_events.csv`: لاگ مصنوعی
- `data/output/procurement_events.xes`: همان لاگ در قالب XES
- `data/output/discovered_process.bpmn`: خروجی پایه PM4Py از Process Discovery
- `data/output/advanced_procurement.bpmn`: مدل BPMN 2.0 تکمیل‌شده با عناصر پیشرفته
- `data/output/validation_report.txt`: گزارش بررسی XML و عناصر BPMN

## 1) نصب و اجرا در ویندوز PowerShell

از پوشه پروژه:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python run_demo.py
```

اگر محیط مجازی قبلاً ساخته شده، فقط آن را فعال کن و `pip install -r requirements.txt` و سپس `python run_demo.py` را اجرا کن.

## 2) نمایش BPMN در مرورگر

پس از اجرای موفق:

```powershell
python -m http.server 8000
```

در مرورگر باز کن:

- http://localhost:8000/viewer/
- برای مشاهده XML: http://localhost:8000/data/output/advanced_procurement.bpmn

برای توقف وب‌سرور `Ctrl+C` بزن.

Viewer از bpmn-js CDN استفاده می‌کند و برای نمایش، اینترنت لازم دارد. فایل BPMN مستقل است و به Viewer وابسته نیست.

## 3) چه چیزهایی را تست کنی؟

1. فایل `advanced_procurement.bpmn` را باز کن و ببین عناصر روی هم نیفتاده باشند.
2. مسیر اصلی را از Start تا End دنبال کن.
3. Event-based Gateway باید دو شاخه انتظار برای پاسخ تأمین‌کننده و انقضای مهلت داشته باشد.
4. `Collect supplier quotations` باید Multi-instance باشد.
5. `Manager approval` باید Timer Boundary Event و Escalation Boundary Event داشته باشد.
6. `Create purchase order` باید Error Boundary Event داشته باشد.
7. داخل فرایند باید یک Event Sub-process برای لغو درخواست وجود داشته باشد.
8. `Supplier evaluation` یک Sub-process است.
9. گزارش اعتبارسنجی را در `data/output/validation_report.txt` بخوان.

## 4) تفسیر خروجی‌ها و محدودیت‌ها

- `discovered_process.bpmn` خروجی واقعی PM4Py از لاگ مصنوعی است؛ PM4Py ممکن است بسته به نسخه، ساختار متفاوتی کشف کند.
- `advanced_procurement.bpmn` یک مدل مرجع BPMN 2.0 است که عناصر معنایی پیشرفته را به‌صورت صریح نشان می‌دهد. این مدل به‌صورت خودکار از لاگ استنتاج نشده است.
- این نمونه برای بررسی ساختار BPMN و نمایش در bpmn-js ساخته شده؛ اجرای عملیاتی و سازگاری کامل با Axelor BPM Studio 3.5.0 تضمین نشده است.
- Multi-instance در این نمونه موازی تعریف شده است. در سیستم واقعی باید collection و تعداد/شرایط اعضا به داده‌های واقعی متصل شوند.
- پیام‌ها، زمان‌سنج‌ها، escalation و error در این نمونه تعریف ساختاری دارند؛ برای اجرای واقعی باید به رخدادها، متغیرها، فرم‌ها و منطق سازمانی متصل شوند.

## 5) ساختار پوشه‌ها

```text
advanced_procurement_demo/
├── run_demo.py
├── requirements.txt
├── README.md
├── src/
│   ├── generate_event_log.py
│   ├── discover_with_pm4py.py
│   └── build_advanced_bpmn.py
├── data/
│   ├── input/
│   └── output/
└── viewer/
    └── index.html
```
