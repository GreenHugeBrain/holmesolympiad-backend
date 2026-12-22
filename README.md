# ჰოლმსის ოლიმპიადა: Backend (Flask REST API)

Flask + Flask-RESTful, SQLAlchemy, Alembic მიგრაციები, JWT ავტორიზაცია, Marshmallow ვალიდაცია,
როლები (student/admin), ფაილების დახურული შენახვა, გადახდის პროვაიდერის აბსტრაქცია, ტესტები.

## გაშვება (დოკერის გარეშე)

საჭიროა Python 3.10 ან ახალი. ბაზა ნაგულისხმევად SQLite-ია (ფაილი `instance/holmes.db`), ცალკე სერვერი არ გჭირდება.

macOS / Linux:

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    cp .env.example .env

Windows (PowerShell):

    py -m venv .venv ; .venv\Scripts\Activate.ps1
    pip install -r requirements-dev.txt
    copy .env.example .env

შემდეგ (ორივე სისტემაზე იგივეა; `FLASK_APP` უკვე `.flaskenv`-შია):

    flask db upgrade                                    # ქმნის ცხრილებს
    flask create-admin --email admin@holmes.ge          # ადმინის ანგარიში
    flask run --port 8000                               # დეველოპმენტის სერვერი
    pytest                                              # ტესტები

API იქნება `http://localhost:8000/api/v1`, შემოწმება: `http://localhost:8000/health`.

## პროდაქშენში გაშვება (დოკერის გარეშე)

1. `.env`-ში: `APP_ENV=production`, ძლიერი `SECRET_KEY`, `JWT_SECRET_KEY`, `PAYMENT_WEBHOOK_SECRET`,
   `CORS_ORIGINS=https://შენი-საიტი.ge`, `BEHIND_PROXY=1`, რეალური `PAYMENT_PROVIDER`.
2. ბაზა: SQLite პატარა ოლიმპიადისთვის საკმარისია. მეტი დატვირთვისთვის დააყენე PostgreSQL და ჩაწერე
   `DATABASE_URL=postgresql://user:pass@localhost:5432/holmes`. შემდეგ `flask db upgrade`.
3. სერვერი (ერთ-ერთი):

       waitress-serve --listen=127.0.0.1:8000 wsgi:app          # Windows და Linux
       gunicorn -b 127.0.0.1:8000 -w 3 wsgi:app                 # მხოლოდ Linux/macOS

4. Nginx ან Caddy დააყენე წინ HTTPS-ით და გადაამისამართე `127.0.0.1:8000`-ზე.
5. Linux-ზე თავისით გასაშვებად (systemd), `/etc/systemd/system/holmes.service`:

       [Unit]
       Description=Holmes Olympiad API
       After=network.target
       [Service]
       WorkingDirectory=/srv/holmes-backend
       ExecStart=/srv/holmes-backend/.venv/bin/gunicorn -b 127.0.0.1:8000 -w 3 wsgi:app
       Restart=always
       User=www-data
       [Install]
       WantedBy=multi-user.target

   შემდეგ: `sudo systemctl enable --now holmes`.

ბექაპისთვის შეინახე ბაზა (SQLite ფაილი ან Postgres dump) და `instance/uploads` საქაღალდე ერთად.

## სტრუქტურა

    app/
      __init__.py        application factory (create_app), CLI, უსაფრთხოების ჰედერები
      config.py          Development / Testing / Production (პროდაქშენში სუსტი საიდუმლოები იბლოკება)
      extensions.py      db, migrate, jwt, cors, limiter
      errors.py          ერთიანი JSON შეცდომები: {"error": {"code","message","details"}}
      security.py        roles_required / student_required / admin_required
      models/            User, Participant, Payment, Submission, Setting, ContactMessage
      schemas.py         Marshmallow ვალიდაცია
      serializers.py     პასუხის ფორმატები
      services/          ბიზნეს ლოგიკა: payments/ (პროვაიდერები), storage, settings, participants
      resources/         Flask-RESTful ენდფოინთები: auth, me, payments, admin, public
    migrations/          Alembic
    tests/               pytest

## ენდფოინთები (`/api/v1`)

| მეთოდი | გზა | წვდომა | აღწერა |
|---|---|---|---|
| POST | /auth/register | საჯარო | რეგისტრაცია + გადახდის სესია (პაროლი მინ. 8 სიმბოლო) |
| POST | /auth/login, /auth/refresh | საჯარო | ტოკენები |
| GET | /auth/me | ავტორიზებული | მომხმარებელი და მონაწილე |
| POST | /payments/checkout | მოსწავლე | გადახდის დაწყება/გაგრძელება |
| POST | /payments/webhook/<provider> | ხელმოწერა | ბანკის callback, იდემპოტენტური |
| POST | /payments/mock/<ref>/complete | მოსწავლე (dev) | გადახდის იმიტაცია (პროდაქშენში გამორთულია) |
| GET | /me/result | მოსწავლე | ქულა/კომენტარი, მხოლოდ გამოქვეყნების შემდეგ |
| GET | /me/result/file | მოსწავლე | საკუთარი ნაშრომის PDF |
| GET | /settings/public | საჯარო | ვიდეოს ბმული, შედეგები გამოქვეყნებულია?, საფასური |
| POST | /contact | საჯარო | შეტყობინება |
| GET | /admin/participants | ადმინი | სია: ?q= &grade= &paid= &page= &per_page= |
| GET | /admin/participants/<id>, /export | ადმინი | დეტალები, CSV |
| PUT | /admin/participants/<id>/grade | ადმინი | {"score","comment"} |
| POST | /admin/participants/<id>/submission | ადმინი | `files`: ერთი PDF ან რამდენიმე სურათი (ერთ PDF-ად ერთიანდება) |
| POST | /admin/submissions/bulk | ადმინი | ბევრი ფაილი, კოდი ფაილის სახელიდან: HO-0147.pdf, HO-0147_2.jpg |
| PUT | /admin/settings | ადმინი | {"video_url","results_published"} |
| GET | /admin/messages | ადმინი | კონტაქტის შეტყობინებები |
| GET | /health | საჯარო | სერვისის შემოწმება |

ავტორიზაცია: `Authorization: Bearer <access_token>`. PDF-ის საჩვენებლად ფრონტენდმა ფაილი
ამ ჰედერით უნდა გადმოიწეროს (fetch → blob → `URL.createObjectURL`), ჩვეულებრივი `<iframe src>` ჰედერს ვერ გაგზავნის.

## რეალური გადახდის დაერთება (TBC / BOG / Flitt)

1. `app/services/payments/` დაამატე ფაილი, რომელიც აგრძელებს `PaymentProvider`-ს:
   `create_checkout(payment)` პროვაიდერთან ქმნის სესიას და აბრუნებს გადახდის URL-ს;
   `parse_webhook(request)` ამოწმებს ხელმოწერას და აბრუნებს `PaymentEvent(reference, "paid"|"failed")`-ს.
2. დაარეგისტრირე `PROVIDERS` ლექსიკონში (`services/payments/__init__.py`) და დააყენე `PAYMENT_PROVIDER`.
3. დეტალები (ავტორიზაცია, ხელმოწერის ალგორითმი, ველების სახელები) აიღე ბანკის ოფიციალური დოკუმენტაციიდან.
   ეს პროვაიდერები აქ დაუწერელია, რადგან მათი API ხელშეკრულების გაფორმების შემდეგ ხელმისაწვდომი დოკუმენტაციით უნდა დაიწეროს.
4. მიიღე გადახდა მხოლოდ webhook-ით (`apply_event`); ბრაუზერის დაბრუნება წარმატების გვერდზე დადასტურებად არ ითვლება.

## უსაფრთხოება და პროდაქშენი

- `APP_ENV=production`: გამორთულია mock-გადახდა, სუსტი `SECRET_KEY`/`JWT_SECRET_KEY`/`PAYMENT_WEBHOOK_SECRET` აჩერებს გაშვებას.
- პაროლები იჰეშება, ლოგინსა და რეგისტრაციაზე rate limit. მრავალ სერვერზე `RATELIMIT_STORAGE_URI=redis://...`.
- ნაშრომები ინახება `UPLOAD_DIR`-ში, არასდროს საჯაროდ; ფაილს მხოლოდ მფლობელი იღებს, და მხოლოდ გამოქვეყნების შემდეგ.
- პროქსის უკან გაშვებისას დააყენე `BEHIND_PROXY=1` და HTTPS დააყენე Nginx/Caddy-ზე.
- რეზერვი: Postgres-ის ბექაპი და `uploads` ტომი ერთად შეინახე.
- საფასური: `REGISTRATION_FEE_MINOR` თეთრებში (1000 = 10.00 ლარი; 0 = უფასო, მაშინ კოდი რეგისტრაციისთანავე გაიცემა).

## ფრონტენდთან შეერთება

ფრონტენდში `localStorage`-ის ნაცვლად ბექენდზე გააკეთე `fetch(`${API}/auth/login`)`; `CORS_ORIGINS`-ში ჩაწერე ფრონტენდის მისამართი.
ფრონტენდის ფორმაში პაროლის მინიმალური სიგრძე 8 უნდა იყოს (ბექენდის წესი).
