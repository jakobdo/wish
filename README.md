# Familiens ønskeliste

En dansk Vue 3-PWA med Vite, Django REST Framework og PostgreSQL. Docker Compose kører PostgreSQL separat, mens Nginx serverer frontend og sender API-kald videre til Django via Gunicorn.

## Start lokalt

Kør fra projektets rod med Docker Compose installeret.

```sh
cp .env.example .env
openssl rand -hex 32
openssl rand -hex 32
```

Sæt de to værdier i `.env` som henholdsvis `DJANGO_SECRET_KEY` og `POSTGRES_PASSWORD`.

```sh
docker compose up --build -d --wait
docker compose exec web python manage.py createsuperuser
```

Åbn [ønskelisten](http://127.0.0.1:4175) og vælg **Admin** for at logge ind. En ny database starter med en tom liste. Behold PostgreSQL-volumenet ved genstart, så listen og kontiene bevares.

Gæster kan se og filtrere ønskerne uden login. Prisfilteret viser ønsker, hvis pris eller prisinterval overlapper det valgte interval. Ønsker uden pris vises, når slideren dækker alle priser. Ønskerne vises i personens gemte rækkefølge med det mest ønskede øverst. Vælg en person og vis alle priser som admin for at trække ønsker op og ned eller flytte dem med pilknapperne i tabellen. Nye ønsker ligger nederst. Adminbrugere kan redigere familiemedlemmer og ønsker fra samme visning. Sletning af et familiemedlem sletter også personens ønsker.

## Produktion på Ubuntu

Sæt en HTTPS-reverse proxy foran den lokale port, tilføj domænet til `DJANGO_ALLOWED_HOSTS` og sæt `DJANGO_SECURE_COOKIES=1`. Proxyen skal videresende den oprindelige Host og sætte `X-Forwarded-Proto: https`. Alle med adressen kan læse listen og produktlinkene uden konto. Browseren kan installere PWA'en over HTTPS eller localhost. Ønskerne hentes fra serveren og kræver en forbindelse.

Produktionen kører på wish.codebreaker.dk med Caddy foran Docker Compose på serverens loopback-port 4175. GitHub Actions bygger og tester produktionsimaget med PostgreSQL ved push til `main`, publicerer det til GHCR og udruller det via SSH med imagets digest.

Serverfilerne ligger i `/opt/wish`. Deploy-brugeren `wish-deploy` kan kun køre den root-ejede modtager `/opt/wish/receive.sh` via sin dedikerede SSH-nøgle. GitHub Actions bruger `WISH_DEPLOY_KEY`, `WISH_DEPLOY_HOST` og `WISH_DEPLOY_KNOWN_HOSTS`. Ved opdatering tages en databasebackup i `/opt/wish/backups/`. Ved fejl gendannes den tidligere webcontainer. Databasemigrationer rulles ikke automatisk tilbage.

Familiens data ligger i PostgreSQL. Flyt eventuelt ønsker mellem installationer med Django `dumpdata wishes` og `loaddata` i en tom database. Eksporten indeholder ingen adminkonti.
