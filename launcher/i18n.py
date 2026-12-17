"""Polish and English texts of the launcher. t('key', **params)."""

import locale

LANGS = ("pl", "en")
_lang = "pl"

S = {
    # --- shell -------------------------------------------------------------
    "nav_play": ("Graj", "Play"),
    "nav_manage": ("Zarządzaj", "Manage"),
    "nav_settings": ("Ustawienia", "Settings"),
    "version_label": ("Launcher {version}", "Launcher {version}"),
    "back": ("← Wstecz", "← Back"),
    "next": ("Dalej →", "Next →"),
    "skip": ("Pomiń na razie", "Skip for now"),
    "cancel": ("Anuluj", "Cancel"),
    "done": ("Gotowe", "Done"),
    "retry": ("Ponów", "Retry"),
    "browse": ("Wskaż folder…", "Browse…"),
    "save": ("Zapisz", "Save"),
    "saved": ("Zapisano.", "Saved."),
    "yes": ("Tak", "Yes"),
    "no": ("Nie", "No"),
    "already_open": ("Launcher jest już otwarty.", "The launcher is already open."),
    "close_busy": (
        "Trwa uruchamianie. Zamknij okno po zakończeniu połączenia.",
        "Still starting. Close the window when the connection is done.",
    ),
    # --- wizard ------------------------------------------------------------
    "wiz_title": ("PATO LIVE · Konfiguracja", "PATO LIVE · Setup"),
    "wiz_step": ("Krok {n} z {total} · {name}", "Step {n} of {total} · {name}"),
    "step_game": ("Gra", "Game"),
    "step_components": ("Komponenty", "Components"),
    "step_mods": ("Mody w GameData", "Mods in GameData"),
    "step_profile": ("Profil", "Profile"),
    "step_mode": ("Tryb gry", "Play mode"),
    "step_test": ("Test i zapis", "Test and save"),
    "wiz_game_head": ("Gdzie jest Kerbal Space Program?", "Where is Kerbal Space Program?"),
    "wiz_game_hint": (
        "Folder z plikiem KSP_x64.exe i katalogiem GameData. PATO sam szuka go w bibliotekach Steam.",
        "The folder with KSP_x64.exe and GameData. PATO looks for it in your Steam libraries.",
    ),
    "wiz_game_found": ("Znaleziono KSP {version}.", "Found KSP {version}."),
    "wiz_game_invalid": (
        "To nie jest folder KSP 1: brak KSP_x64.exe albo GameData.",
        "This is not a KSP 1 folder: KSP_x64.exe or GameData is missing.",
    ),
    "wiz_comp_head": ("Sprawdzamy, czego PATO potrzebuje", "Checking what PATO needs"),
    "wiz_comp_todo": (
        "Do zainstalowania (tylko komponenty zatwierdzone przez PATO)",
        "To install (only components approved by PATO)",
    ),
    "wiz_comp_install": (
        "Zainstaluj {name} {version} → GameData\\{folder}",
        "Install {name} {version} → GameData\\{folder}",
    ),
    "wiz_comp_replace": (
        "Zastąp obecny {name} wersją {version} (stary folder trafi do kopii)",
        "Replace the current {name} with {version} (the old folder is kept as a backup)",
    ),
    "wiz_comp_nothing": ("Wszystkie wymagane komponenty są gotowe.", "All required components are ready."),
    "wiz_comp_note": (
        "Istniejących folderów w GameData nie nadpisujemy bez Twojej zgody. Paczka jest sprawdzana sumą SHA-256.",
        "Existing GameData folders are never overwritten without your consent. The package is checked by SHA-256.",
    ),
    "wiz_comp_running": ("Zamknij KSP, aby zainstalować komponenty.", "Close KSP to install components."),
    "wiz_comp_no_archive": (
        "Brak paczki {archive} obok PATO.exe. Rozpakuj cały ZIP PATO.",
        "{archive} is missing next to PATO.exe. Extract the whole PATO ZIP.",
    ),
    "install_next": ("Zainstaluj i dalej →", "Install and continue →"),
    "wiz_mods_head": ("Twoje mody — nic tu nie ruszamy", "Your mods — we leave them alone"),
    "wiz_mods_note": (
        "Opcjonalnych modów nie instalujemy, tylko pokazujemy, czy PATO je widzi.",
        "Optional mods are not installed by PATO; it only shows whether it sees them.",
    ),
    "wiz_profile_head": ("Twój profil", "Your profile"),
    "profile_name": ("Nazwa profilu (np. Twój pseudonim)", "Profile name (e.g. your nickname)"),
    "language": ("Język", "Language"),
    "wiz_mode_head": ("Wybierz sposób gry", "Choose how you play"),
    "mode_host": ("Hostuję", "I host"),
    "mode_host_desc": (
        "PATO działa na moim komputerze. Zapraszam znajomego kodem.",
        "PATO runs on my PC. I invite a friend with a code.",
    ),
    "mode_join": ("Dołączam", "I join"),
    "mode_join_desc": (
        "Znajomy hostuje. Wklejam jednorazowy kod PATO albo PATO-NET.",
        "A friend hosts. I paste a one-time PATO or PATO-NET code.",
    ),
    "mode_server": ("Własny serwer", "Own server"),
    "mode_server_desc": (
        "Mamy serwer PATO z HTTPS. Podaję adres, gracza i hasła.",
        "We run a PATO server with HTTPS. I enter its address, player and secrets.",
    ),
    "host_network": ("Udostępniaj w", "Share on"),
    "net_local": ("Tylko ten komputer", "This computer only"),
    "net_lan": ("LAN / VPN  ·  {ip}", "LAN / VPN  ·  {ip}"),
    "names_head": ("Nazwy graczy w agencji", "Player names in the agency"),
    "seat_p1": ("Gospodarz", "Host"),
    "seat_p2": ("Gość", "Guest"),
    "luna_url": ("Flota Luna (opcjonalnie)", "Luna fleet (optional)"),
    "join_note": (
        "Kod wkleisz przy pierwszym starcie sesji. Po połączeniu w LAN/VPN gospodarz jest zapamiętany.",
        "You paste the code when you first start a session. A LAN/VPN host is remembered afterwards.",
    ),
    "server_url": ("Adres serwera (https://…)", "Server address (https://…)"),
    "server_player": ("Gracz", "Player"),
    "server_view": ("Hasło podglądu", "Viewer password"),
    "server_ingest": ("Token kolektora", "Collector token"),
    "err_server_url": (
        "Adres musi mieć postać https://host[:port], bez ścieżki.",
        "The address must be https://host[:port] without a path.",
    ),
    "err_server_player": ("Wybierz gracza p1 albo p2.", "Choose player p1 or p2."),
    "err_server_secrets": ("Podaj hasło podglądu i token kolektora.", "Enter the viewer password and the collector token."),
    "wiz_test_head": ("Sprawdzamy połączenie", "Checking the connection"),
    "test_run": ("Uruchom test", "Run the test"),
    "test_running": ("Test w toku…", "Testing…"),
    "test_host_ok": (
        "Usługa PATO uruchomiona i odpowiada (HTTPS, własny certyfikat). Gracze: {players}.",
        "The PATO service started and answers (HTTPS, own certificate). Players: {players}.",
    ),
    "test_server_ok": ("Serwer PATO odpowiada. Gracze: {players}.", "The PATO server answers. Players: {players}."),
    "test_join_skip": (
        "Połączenie z gospodarzem sprawdzisz przy pierwszej sesji: kod jest jednorazowy.",
        "The host connection is checked at your first session: the code is single-use.",
    ),
    "test_mod_ok": ("Telemachus ustawiony na 127.0.0.1:{port}.", "Telemachus set to 127.0.0.1:{port}."),
    "test_mod_missing": (
        "Telemachus nie jest zainstalowany. PATO zapyta o niego przy starcie sesji.",
        "Telemachus is not installed. PATO asks about it when a session starts.",
    ),
    "test_fail": ("Test nie przeszedł: {error}", "The test failed: {error}"),
    "test_telemetry_later": (
        "Telemetria z gry pojawi się po starcie lotu (nie blokuje zapisu).",
        "Game telemetry appears once you fly (it does not block saving).",
    ),
    "wiz_shortcut": ("Utwórz skrót „Graj z PATO” na pulpicie", "Create a “Play with PATO” desktop shortcut"),
    "wiz_save": ("Zapisz i przejdź do gry →", "Save and go to Play →"),
    "wiz_saved_note": (
        "Konfiguracja zostanie zapisana w Twoim profilu Windows (DPAPI).",
        "The setup is saved in your Windows profile (DPAPI).",
    ),
    # --- mods table --------------------------------------------------------
    "col_mod": ("Mod", "Mod"),
    "col_version": ("Wersja", "Version"),
    "col_approved": ("Zatwierdzona", "Approved"),
    "col_role": ("Rola", "Role"),
    "col_state": ("Stan", "State"),
    "role_required": ("wymagany", "required"),
    "role_optional": ("opcjonalny", "optional"),
    "role_unsupported": ("nieobsługiwany", "unsupported"),
    "state_ok": ("✓ gotowy", "✓ ready"),
    "state_present": ("✓ wykryty", "✓ detected"),
    "state_missing": ("brak", "not installed"),
    "state_incomplete": ("niekompletny", "incomplete"),
    "state_unverified": ("inna wersja niż zatwierdzona", "not the approved build"),
    "state_conflict": ("konflikt — decyzja należy do Ciebie", "conflict — your call"),
    "mods_others": ("Inne mody: {count} — PATO ich nie dotyka", "Other mods: {count} — PATO does not touch them"),
    # --- play --------------------------------------------------------------
    "play_last": ("Ostatnia sesja · {when}", "Last session · {when}"),
    "play_first": ("Pierwsza sesja", "First session"),
    "play_running": ("Sesja trwa · {elapsed}", "Session running · {elapsed}"),
    "when_today": ("dziś {time}", "today {time}"),
    "when_yesterday": ("wczoraj {time}", "yesterday {time}"),
    "when_days": ("{n} dni temu", "{n} days ago"),
    "line_host_local": ("Host · tylko ten komputer", "Host · this computer only"),
    "line_host_lan": ("Host · LAN / VPN {ip}", "Host · LAN / VPN {ip}"),
    "line_join_saved": ("Dołączanie · zapamiętany gospodarz {ip}", "Join · remembered host {ip}"),
    "line_join_code": ("Dołączanie · potrzebny kod od gospodarza", "Join · code from the host needed"),
    "line_server": ("Własny serwer · gracz {user}", "Own server · player {user}"),
    "start_session": ("▶  START SESJI", "▶  START SESSION"),
    "stop_session": ("■  ZAKOŃCZ SESJĘ", "■  END SESSION"),
    "launch_ksp": ("Uruchom też KSP", "Also launch KSP"),
    "ksp_keeps": ("KSP działa dalej po zakończeniu sesji.", "KSP keeps running after the session ends."),
    "host_session": ("Hostuj sesję", "Host session"),
    "join_friend": ("Dołącz do znajomego…", "Join a friend…"),
    "open_portal": ("Otwórz PATO LIVE ↗", "Open PATO LIVE ↗"),
    "invite_net": ("Zaproś przez internet…", "Invite over the internet…"),
    "invite_lan": ("Zaproś w LAN…", "Invite on LAN…"),
    "readiness": ("Gotowość", "Readiness"),
    "connection": ("Połączenie", "Connection"),
    "check_game_missing": ("Brak folderu KSP", "KSP folder not set"),
    "check_ksp_ok": ("KSP {version}", "KSP {version}"),
    "check_ksp_untested": ("KSP {version} (nietestowana)", "KSP {version} (untested)"),
    "check_ksp_unknown": ("KSP (wersja nieznana)", "KSP (unknown version)"),
    "check_ksp_unsupported": ("KSP {version} — nieobsługiwana", "KSP {version} — unsupported"),
    "check_telemachus_ok": ("Telemachus {version}", "Telemachus {version}"),
    "check_telemachus_missing": ("Telemachus — brak", "Telemachus — missing"),
    "check_telemachus_incomplete": ("Telemachus — niekompletny", "Telemachus — incomplete"),
    "check_telemachus_unverified": ("Telemachus {version} — niezatwierdzony", "Telemachus {version} — not approved"),
    "check_unsupported": ("{name} — nieobsługiwany", "{name} — unsupported"),
    "check_addon_ok": ("PATO add-on", "PATO add-on"),
    "check_addon_missing": ("PATO add-on (opcjonalny)", "PATO add-on (optional)"),
    "check_port": ("Telemetria {host}:{port}", "Telemetry {host}:{port}"),
    "check_ksp_running": ("KSP działa", "KSP is running"),
    "check_ksp_closed": ("KSP zamknięte", "KSP is closed"),
    "conn_service": ("Usługa PATO", "PATO service"),
    "conn_telemetry": ("Telemetria", "Telemetry"),
    "conn_internet": ("Połączenie internetowe", "Internet link"),
    "st_idle": ("Gotowy do startu. PATO nie działa.", "Ready. PATO is not running."),
    "st_starting_host": ("Uruchamianie PATO…", "Starting PATO…"),
    "st_starting_join": ("Łączenie z gospodarzem…", "Connecting to the host…"),
    "st_starting_server": ("Łączenie z serwerem…", "Connecting to the server…"),
    "st_waiting": (
        "PATO działa. Czekam na telemetrię z gry: załaduj lot z zasilaną anteną Telemachusa. PATO ponawia połączenie.",
        "PATO is running. Waiting for game telemetry: load a flight with a powered Telemachus antenna. PATO keeps retrying.",
    ),
    "st_flight": ("Gra połączona. Czekam na start lotu.", "Game connected. Waiting for a flight."),
    "st_live": ("Telemetria płynie do PATO LIVE.", "Telemetry is flowing to PATO LIVE."),
    "st_http_401": ("Serwer odrzucił token kolektora (401). Sprawdź profil.", "The server rejected the collector token (401). Check the profile."),
    "st_http_403": ("Serwer odmówił dostępu (403). Sprawdź profil.", "The server refused access (403). Check the profile."),
    "st_http_409": ("Inny kolektor używa tego samego tokenu (409).", "Another collector uses the same token (409)."),
    "st_http_429": ("Za dużo odczytów naraz (429). PATO zwolni i ponowi.", "Too many readings at once (429). PATO slows down and retries."),
    "st_unreachable_join": (
        "Gospodarz nie odpowiada ({error}). Sprawdź, czy ma uruchomione PATO, czy wybrano właściwą sieć LAN/VPN i czy port 18940 jest dostępny.",
        "The host does not answer ({error}). Check that PATO runs there, the right LAN/VPN is used and port 18940 is reachable.",
    ),
    "st_unreachable_server": (
        "Serwer nie odpowiada ({error}). Sprawdź adres serwera, hasło podglądu i połączenie z internetem.",
        "The server does not answer ({error}). Check the server address, the viewer password and your internet connection.",
    ),
    "st_unreachable_host": (
        "Nie udało się uruchomić usługi PATO ({error}). Port 18940 może zajmować inny program albo druga kopia PATO.",
        "The PATO service could not start ({error}). Another program or a second PATO may be using port 18940.",
    ),
    "st_lost_join": (
        "Gospodarz przestał odpowiadać. PATO sprawdza co 10 s; poproś go o uruchomienie PATO albo sprawdź LAN/VPN.",
        "The host stopped answering. PATO checks every 10 s; ask them to start PATO or check the LAN/VPN.",
    ),
    "st_lost_server": (
        "Serwer przestał odpowiadać. PATO sprawdza co 10 s; sprawdź połączenie z internetem.",
        "The server stopped answering. PATO checks every 10 s; check your internet connection.",
    ),
    "st_back": ("Połączenie wróciło. Czekam na telemetrię.", "The connection is back. Waiting for telemetry."),
    "st_stopped": ("PATO zatrzymane. Możesz dalej grać w KSP.", "PATO stopped. You can keep playing KSP."),
    "st_error": ("Nie udało się: {error}", "Failed: {error}"),
    "pill_idle": ("GOTOWY", "READY"),
    "pill_starting": ("ŁĄCZENIE", "CONNECTING"),
    "pill_waiting": ("CZEKAM", "WAITING"),
    "pill_flight": ("GRA", "GAME"),
    "pill_live": ("NA ŻYWO", "LIVE"),
    "pill_offline": ("BRAK POŁĄCZENIA", "NO CONNECTION"),
    "pill_error": ("BŁĄD", "ERROR"),
    "net_fetching": ("Pobieranie kodu Magic Wormhole…", "Getting a Magic Wormhole code…"),
    "net_connected": ("Połączenie internetowe PATO aktywne.", "PATO internet link active."),
    "invite_title": ("Zaproś gracza", "Invite a player"),
    "invite_kicker_net": ("Przez internet · Magic Wormhole", "Over the internet · Magic Wormhole"),
    "invite_kicker_lan": ("LAN / VPN", "LAN / VPN"),
    "invite_net_details": (
        "Skopiowano do schowka. Jednorazowy · ważny 10 minut · nie zamykaj launchera.",
        "Copied to the clipboard. Single-use · valid 10 minutes · keep the launcher open.",
    ),
    "invite_lan_details": (
        "Skopiowano do schowka. Jednorazowy · ważny 10 minut · później połączenie działa bez kodu.",
        "Copied to the clipboard. Single-use · valid 10 minutes · later the link works without a code.",
    ),
    "copy_again": ("Kopiuj ponownie", "Copy again"),
    "join_title": ("Dołącz do znajomego", "Join a friend"),
    "join_prompt": ("Wklej jednorazowy kod od gospodarza:", "Paste the one-time code from the host:"),
    "join_use_saved": ("Połączyć się z zapamiętanym gospodarzem?", "Connect to the remembered host?"),
    "ask_title": ("Telemetria KSP", "KSP telemetry"),
    "confirm_new_invite": (
        "Zakończyć poprzednie zaproszenie lub połączenie i utworzyć nowy kod?",
        "End the previous invitation or link and create a new code?",
    ),
    "no_profile": ("Brak profilu. Uruchom kreator w Ustawieniach.", "No profile. Run the setup in Settings."),
    # --- manage ------------------------------------------------------------
    "tab_components": ("Komponenty i mody", "Components and mods"),
    "tab_updates": ("Aktualizacje", "Updates"),
    "tab_repair": ("Naprawa", "Repair"),
    "tab_diag": ("Diagnostyka", "Diagnostics"),
    "rescan": ("Odśwież", "Rescan"),
    "install": ("Zainstaluj…", "Install…"),
    "update": ("Aktualizuj…", "Update…"),
    "blocked_running": (
        "Zamknij KSP i zakończ sesję PATO, aby zmieniać komponenty.",
        "Close KSP and end the PATO session to change components.",
    ),
    "upd_none": ("Wszystkie zatwierdzone komponenty są aktualne.", "All approved components are up to date."),
    "upd_available": (
        "{name}: zainstalowana {installed}, zatwierdzona {approved}.",
        "{name}: installed {installed}, approved {approved}.",
    ),
    "upd_note": (
        "Launcher nigdy nie aktualizuje modów sam ani w trakcie sesji. Zatwierdzone wersje przychodzą razem z nowym wydaniem PATO.",
        "The launcher never updates mods on its own or during a session. Approved versions come with a new PATO release.",
    ),
    "confirm_install": ("Zainstalować {name} {version} do GameData?", "Install {name} {version} into GameData?"),
    "confirm_replace": (
        "Zastąpić obecny folder GameData\\{folder} wersją {version}?\nStary folder zostanie przeniesiony do:\n{backup}",
        "Replace the current GameData\\{folder} with {version}?\nThe old folder is moved to:\n{backup}",
    ),
    "done_install": ("Gotowe: {name} {version}, telemetria 127.0.0.1:{port}.", "Done: {name} {version}, telemetry 127.0.0.1:{port}."),
    "done_backup": ("Poprzednia wersja jest w: {path}", "The previous version is in: {path}"),
    "repair_desc": (
        "Sprawdza pliki Telemachusa względem zatwierdzonych sum, adres telemetrii i folder gry. Naprawa niczego nie usuwa: wymieniany folder trafia do kopii.",
        "Checks the Telemachus files against the approved checksums, the telemetry address and the game folder. Repair deletes nothing: a replaced folder is kept as a backup.",
    ),
    "repair_check": ("Sprawdź", "Check"),
    "repair_fix": ("Napraw…", "Repair…"),
    "repair_ok": ("Nie znaleziono problemów.", "No problems found."),
    "repair_files": (
        "Pliki Telemachusa różnią się od zatwierdzonych albo ich brakuje.",
        "The Telemachus files differ from the approved ones or are missing.",
    ),
    "repair_port": ("Telemachus nasłuchuje na {host} zamiast 127.0.0.1.", "Telemachus listens on {host} instead of 127.0.0.1."),
    "repair_game": ("Folder KSP jest nieprawidłowy. Wskaż go w Ustawieniach → Połączenie.", "The KSP folder is invalid. Set it in Settings → Connection."),
    "repair_port_fixed": ("Ustawiono telemetrię na 127.0.0.1:{port}.", "Telemetry set to 127.0.0.1:{port}."),
    "diag_run": ("Uruchom testy", "Run tests"),
    "diag_copy": ("Kopiuj raport", "Copy report"),
    "diag_folder": ("Otwórz folder danych", "Open data folder"),
    "diag_copied": ("Raport skopiowany.", "Report copied."),
    "diag_note": (
        "Raport nie zawiera haseł, tokenów, kodów zaproszeń, adresu prywatnego serwera ani nazwy użytkownika Windows.",
        "The report has no passwords, tokens, invitation codes, private server address or Windows user name.",
    ),
    # --- settings ----------------------------------------------------------
    "tab_profiles": ("Profile", "Profiles"),
    "tab_connection": ("Połączenie", "Connection"),
    "tab_backup": ("Kopia zapasowa", "Backup"),
    "tab_language": ("Język i skrót", "Language and shortcut"),
    "conn_ok": ("Połączenie działa.", "The connection works."),
    "col_profile": ("Profil", "Profile"),
    "col_mode": ("Tryb", "Mode"),
    "col_last": ("Ostatnio", "Last used"),
    "prof_new": ("Nowy profil…", "New profile…"),
    "prof_rename": ("Zmień nazwę…", "Rename…"),
    "prof_delete": ("Usuń…", "Delete…"),
    "prof_use": ("Użyj", "Use"),
    "rerun_wizard": ("Uruchom kreator ponownie", "Run setup again"),
    "prof_note": (
        "Profile są zaszyfrowane DPAPI w %LOCALAPPDATA%\\PATO Live Community.",
        "Profiles are DPAPI-encrypted in %LOCALAPPDATA%\\PATO Live Community.",
    ),
    "prof_new_prompt": ("Nazwa nowego profilu:", "Name of the new profile:"),
    "prof_rename_prompt": ("Nowa nazwa profilu:", "New profile name:"),
    "prof_delete_confirm": (
        "Usunąć profil {name}? Zapamiętane połączenie zostanie zapomniane.",
        "Delete the profile {name}? Its remembered connection is forgotten.",
    ),
    "never": ("nigdy", "never"),
    "game_folder": ("Folder gry", "Game folder"),
    "active_profile": ("Profil: {name}", "Profile: {name}"),
    "conn_test": ("Testuj połączenie", "Test connection"),
    "conn_join_saved": ("Zapamiętany gospodarz: {ip}", "Remembered host: {ip}"),
    "conn_join_none": ("Brak zapamiętanego gospodarza.", "No remembered host."),
    "conn_forget": ("Zapomnij gospodarza", "Forget the host"),
    "conn_locked": ("Zakończ sesję, aby zmienić połączenie.", "End the session to change the connection."),
    "bk_export": ("Zapisz kopię…", "Save a backup…"),
    "bk_restore": ("Odtwórz z kopii…", "Restore from backup…"),
    "bk_desc": (
        "Kopia zawiera ustawienia i profile w postaci zaszyfrowanej (DPAPI). Odtworzysz ją tylko na tym samym koncie Windows. Nie wysyłaj jej nikomu.",
        "The backup holds your settings and profiles, encrypted (DPAPI). It restores only on the same Windows account. Do not send it to anyone.",
    ),
    "bk_saved": ("Kopia zapisana: {path}", "Backup saved: {path}"),
    "bk_restored": ("Przywrócono ustawienia z kopii.", "Settings restored from the backup."),
    "bk_invalid": ("To nie jest kopia PATO z tego konta Windows.", "This is not a PATO backup from this Windows account."),
    "bk_confirm": (
        "Zastąpić obecne ustawienia kopią? Obecne zostaną zachowane jako launcher.before-restore-<data>.dat.",
        "Replace the current settings with the backup? The current ones are kept as launcher.before-restore-<date>.dat.",
    ),
    "bk_auto": (
        "Przed każdą zmianą formatu i odtworzeniem launcher sam zachowuje poprzedni plik.",
        "Before any format change or restore the launcher keeps the previous file itself.",
    ),
    "ip_gone": (
        "Adresu {ip} nie ma już na tym komputerze (zmiana sieci albo wyłączony VPN). Hostować tylko na tym komputerze? Sieć zmienisz w Ustawienia → Połączenie.",
        "The address {ip} is no longer on this PC (network changed or VPN off). Host on this computer only? Change the network in Settings → Connection.",
    ),
    "lang_auto": ("Jak w systemie", "System default"),
    "shortcut": ("Skrót na pulpicie", "Desktop shortcut"),
    "shortcut_done": (
        "Na pulpicie jest „Graj z PATO”. Uruchamia ostatnią sesję.",
        "“Play with PATO” is on the desktop. It starts your last session.",
    ),
    "shortcut_frozen": ("Skrót tworzy się z rozpakowanej wersji PATO.exe.", "The shortcut is made from the extracted PATO.exe."),
}

# Messages raised by the 1.x connection code, which stays Polish-only.
MESSAGES = {
    "Wklej cały kod PATO od gospodarza.": "Paste the whole PATO code from the host.",
    "Kod musi wskazywać komputer w LAN lub VPN.": "The code must point to a computer on a LAN or VPN.",
    "Ten serwer ma inny certyfikat niż zapisany w zaproszeniu.": "This server has a different certificate than the invitation.",
    "Kod wygasł lub został użyty. Poproś o nowy.": "The code expired or was used. Ask for a new one.",
    "Pod tym adresem nie odpowiada PATO.": "PATO does not answer at this address.",
    "Usługa PATO nie uruchomiła się.": "The PATO service did not start.",
    "Wklej cały kod internetowy PATO-NET od gospodarza.": "Paste the whole PATO-NET internet code from the host.",
    "Po obu stronach wybrano ten sam tryb.": "Both sides chose the same mode.",
    "Gospodarz nie udostępnił sesji PATO.": "The host did not share a PATO session.",
    "Połączenie internetowe PATO aktywne.": "PATO internet link active.",
    "Drugi gracz zakończył sesję internetową.": "The other player ended the internet session.",
    "Przerwa w połączeniu. PATO próbuje połączyć ponownie.": "Connection interrupted. PATO is reconnecting.",
    "Połączenie internetowe zakończone.": "Internet link ended.",
    "Działa inna kopia KSP. Wybierz jej folder albo zamknij ją przed startem.": "Another copy of KSP is running. Choose its folder or close it first.",
    "Zamknij KSP na czas pierwszego dodania telemetrii.": "Close KSP while telemetry is added for the first time.",
    "Dodać Telemachusa do GameData w wybranym folderze KSP?": "Add Telemachus to GameData in the selected KSP folder?",
    "Istniejąca instalacja Telemachusa jest niekompletna. Sprawdź ją w GameData.": "The existing Telemachus installation is incomplete. Check it in GameData.",
    "Zamknij grę, aby ustawić lokalny adres telemetrii.": "Close the game to set the local telemetry address.",
    "Paczka Telemachusa ma inną sumę kontrolną.": "The Telemachus package has a different checksum.",
    "Nie można odczytać adresu i portu Telemachusa.": "Cannot read the Telemachus address and port.",
    "Skrót tworzy się z rozpakowanej wersji PATO.exe.": "The shortcut is made from the extracted PATO.exe.",
    "Profil zapisała nowsza wersja PATO.": "A newer PATO version saved this profile.",
}


def system_language():
    try:
        import ctypes

        lang = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return "pl" if lang == 0x15 else "en"
    except (AttributeError, OSError):
        code = (locale.getlocale()[0] or "").lower()
        return "pl" if code.startswith(("pl", "polish")) else "en"


def set_language(lang):
    global _lang
    _lang = lang if lang in LANGS else system_language()


def language():
    return _lang


def t(key, **params):
    text = S[key][LANGS.index(_lang)]
    return text.format(**params) if params else text


def message(text):
    """Translate a known Polish message of the connection code."""
    text = str(text)
    if _lang == "en":
        if text in MESSAGES:
            return MESSAGES[text]
        if text.startswith("Ustawić telemetrię gry na 127.0.0.1:"):
            port = text.split(":", 1)[1].split("?", 1)[0]
            return f"Set game telemetry to 127.0.0.1:{port}? PATO keeps a copy of the mod config."
        if text.startswith("Nie udało się utrzymać połączenia internetowego ("):
            kind = text.split("(", 1)[1].split(")", 1)[0]
            return f"The internet link could not be kept ({kind}). Create a new code and check internet access."
    return text
