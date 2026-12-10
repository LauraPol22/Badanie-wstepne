# Raport z realizacji pilotażowego badania lokalnego

### 1. Cel badania pilotażowego

Celem badania pilotażowego było przygotowanie i weryfikacja środowiska oraz procedury pomiarowej, które zostaną wykorzystane w docelowych badaniach porównawczych protokołów HTTP/2 i HTTP/3.

Badanie pilotażowe miało przede wszystkim potwierdzić:

- poprawność konfiguracji serwera obsługującego HTTP/2 i HTTP/3;
- możliwość wykonywania automatycznych pomiarów za pomocą narzędzia curl i skryptu Python;
- poprawność rejestrowania podstawowych metryk wydajnościowych;
- możliwość symulowania opóźnień i strat pakietów za pomocą narzędzia tc/netem;
- poprawność zapisu wyników do pliku CSV;
- możliwość wykonywania pomiarów przy różnym poziomie współbieżności;
- możliwość definiowania konfiguracji eksperymentu w zewnętrznym pliku YAML;
- poprawność automatycznego uruchamiania różnych scenariuszy sieciowych na podstawie konfiguracji;
- poprawność automatycznego przywracania domyślnych parametrów sieciowych po zakończeniu scenariusza lub przerwaniu działania skryptu.

Badanie pilotażowe nie miało na celu wyciągania ostatecznych wniosków dotyczących przewagi wydajnościowej jednego z protokołów. Jego zadaniem było sprawdzenie poprawności przygotowanej metodyki i automatyzacji pomiarów.

### 2. Przygotowane środowisko badawcze

Do przeprowadzenia testów lokalnych wykorzystano system Fedora 44.

Skonfigurowano serwer Nginx w wersji 1.30.7 z obsługą protokołów HTTP/2 oraz HTTP/3. Serwer udostępniał zasoby testowe o rozmiarach:

- 1 KB;
- 1 MB;
- 10 MB.

Do generowania żądań wykorzystano narzędzie curl w wersji 8.18.0, skompilowane z obsługą HTTP/2 i HTTP/3. Automatyzację pomiarów zrealizowano w języku Python 3.14.7.

Do symulowania warunków sieciowych wykorzystano narzędzie tc/netem. Konfigurację eksperymentu zapisano w zewnętrznym pliku YAML, odczytywanym przez skrypt z wykorzystaniem biblioteki PyYAML. Pozwoliło to oddzielić definicję parametrów i scenariuszy badawczych od logiki skryptu pomiarowego.

### 3. Zrealizowane prace i automatyzacja procedury

W ramach badania pilotażowego wykonano następujące czynności.

**Konfiguracja serwera**

- uruchomiono serwer Nginx;
- skonfigurowano obsługę HTTP/2 i HTTP/3;
- przygotowano certyfikat TLS na potrzeby lokalnych testów;
- potwierdzono poprawne udostępnianie zasobów przez oba protokoły.

**Przygotowanie automatyzacji pomiarów**

- opracowano skrypt Python uruchamiający żądania curl;
- dodano obsługę obu protokołów;
- przygotowano automatyczne testowanie trzech rozmiarów plików;
- zaimplementowano rozgrzewkę serwera przed pomiarami;
- skonfigurowano trzy powtórzenia testowe;
- dodano dwa poziomy współbieżności: 1 i 8 równoległych żądań;
- zaimplementowano automatyczny zapis wyników do CSV po każdym pomiarze;
- dodano odczyt parametrów eksperymentu z pliku YAML;
- przygotowano zewnętrzną konfigurację obejmującą protokoły, pliki, poziomy współbieżności, liczbę powtórzeń i scenariusze sieciowe.

**Rejestrowanie metryk**

Skrypt zapisuje następujące informacje:

- faktycznie używaną wersję HTTP;
- kod odpowiedzi HTTP;
- czas nawiązania połączenia raportowany przez curl;
- czas zakończenia etapu uzgadniania TLS raportowany przez curl;
- TTFB (Time To First Byte);
- całkowity czas transferu;
- liczbę pobranych bajtów;
- oczekiwany rozmiar zasobu;
- prędkość pobierania raportowaną przez curl;
- nazwę scenariusza sieciowego, skonfigurowane opóźnienie i poziom strat pakietów;
- informację o błędach.

Dodano kontrolę poprawności odpowiedzi: skrypt sprawdza, czy kod HTTP wynosi 200 oraz czy rozmiar pobranego zasobu odpowiada oczekiwanej wartości. Wyniki są zapisywane do pliku CSV po każdym żądaniu, dzięki czemu częściowe wyniki pozostają dostępne również w przypadku przerwania eksperymentu.

**Automatyzacja warunków sieciowych**

W pliku YAML zdefiniowano trzy scenariusze:

1. `baseline` – bez dodatkowego opóźnienia i strat pakietów;
2. `latency` – opóźnienie 50 ms bez dodatkowych strat pakietów;
3. `latency_loss` – opóźnienie 50 ms oraz straty pakietów na poziomie 1%.

Skrypt automatycznie odczytuje konfigurację i ustawia odpowiednie parametry tc/netem przed rozpoczęciem pomiarów w danym scenariuszu. Po zakończeniu każdego scenariusza usuwa wprowadzone reguły. Dodatkowy mechanizm zabezpieczający wykonuje reset również w przypadku wystąpienia wyjątku lub przerwania skryptu przez użytkownika.

Poprawność ustawiania parametrów i resetowania reguł sprawdzono w osobnym teście kontrolnym. Zweryfikowano zarówno konfigurację poszczególnych scenariuszy, jak i przywrócenie domyślnej kolejki interfejsu po resecie. Przetestowano także zachowanie mechanizmu resetowania po przerwaniu testu za pomocą `Ctrl+C`.

### 4. Wyniki weryfikacji skryptu

Po wdrożeniu konfiguracji YAML i automatycznego uruchamiania scenariuszy sieciowych wykonano pełny lokalny test integracyjny.

Macierz pomiarowa obejmowała:

- 2 protokoły;
- 3 rozmiary zasobów;
- 3 powtórzenia;
- 2 poziomy współbieżności: 1 i 8 żądań;
- 3 scenariusze sieciowe.

W przypadku współbieżności równej 8 każde uruchomienie batcha obejmowało osiem niezależnych procesów curl. Łącznie uzyskano 162 rekordy pomiarowe na jeden scenariusz i 486 rekordów dla wszystkich trzech scenariuszy.

Wyniki kontroli poprawności:

- 486 zarejestrowanych pomiarów;
- 243 pomiary HTTP/2;
- 243 pomiary HTTP/3;
- 162 pomiary w scenariuszu `baseline`;
- 162 pomiary w scenariuszu `latency`;
- 162 pomiary w scenariuszu `latency_loss`;
- 486 odpowiedzi z kodem HTTP 200;
- 0 błędów;
- 0 nieprawidłowych rozmiarów pobranych zasobów.

Wszystkie rekordy zawierały oczekiwaną wersję protokołu: HTTP/2 lub HTTP/3. Wyniki zostały zapisane w pliku `wyniki_pomiarow.csv`.

Test integracyjny potwierdził również automatyczne przełączanie scenariuszy oraz przywracanie domyślnej konfiguracji interfejsu po zakończeniu pomiarów. Po zakończeniu pełnego uruchomienia sprawdzono, że interfejs wrócił do stanu `noqueue`.

Uzyskane wyniki potwierdzają poprawność techniczną przygotowanej procedury pomiarowej. Nie stanowią jednak podstawy do oceny, który protokół jest wydajniejszy, ponieważ testy przeprowadzono lokalnie na interfejsie loopback.

### 5. Ograniczenia dotychczasowych testów

Dotychczasowe testy przeprowadzono w środowisku lokalnym, z wykorzystaniem interfejsu loopback. W Azure mechanizm tc/netem będzie stosowany na rzeczywistym interfejsie sieciowym maszyny wirtualnej. Ponadto opóźnienie musi być skonfigurowane świadomie w obu kierunkach, aby uzyskać określony wpływ na RTT. Samo `delay 50ms` na jednym interfejsie oznacza opóźnienie ruchu wychodzącego w tym kierunku, a nie automatycznie 50 ms RTT.

Testy z wykorzystaniem tc/netem potwierdziły możliwość technicznego wprowadzania opóźnień i strat pakietów, ale nie stanowią jeszcze podstawy do porównywania wydajności protokołów w docelowym środowisku.

Przy poziomie współbieżności 8 skrypt uruchamia osiem niezależnych procesów curl, a więc osiem niezależnych żądań i połączeń. Nie jest to test multipleksowania ośmiu strumieni w ramach jednego połączenia HTTP/2.

Nie uzyskano jeszcze miarodajnych pomiarów wykorzystania CPU procesów roboczych serwera. Sprawdzono możliwość monitorowania wykorzystania CPU procesów Nginx za pomocą narzędzia pidstat, jednak dotychczasowy odczyt nie stanowił miarodajnego pomiaru obciążenia procesów roboczych. W środowisku Azure pomiar wykorzystania CPU zostanie przeprowadzony osobno po stronie klienta i serwera, z wykorzystaniem Azure Monitor lub odpowiedniego mechanizmu monitorowania systemu. Dane będą analizowane w odniesieniu do poszczególnych serii pomiarowych.

Lokalne testy automatyzacji scenariuszy sieciowych miały charakter weryfikacyjny. Nie są traktowane jako odwzorowanie rzeczywistych warunków komunikacji międzyregionalnej, ponieważ wykorzystanie interfejsu loopback nie odpowiada charakterystyce połączenia pomiędzy dwiema maszynami wirtualnymi.

### 6. Plan dalszych prac

Kolejnym etapem będzie przeniesienie przygotowanego środowiska do chmury Microsoft Azure.

Planowane jest wykorzystanie dwóch maszyn wirtualnych:

- maszyny serwerowej w regionie West Europe;
- maszyny klienckiej w regionie East US.

W środowisku chmurowym zostaną przeprowadzone właściwe pomiary porównawcze HTTP/2 i HTTP/3 w różnych warunkach sieciowych:

- bez dodatkowych zakłóceń;
- z wprowadzonym opóźnieniem;
- z wprowadzonym opóźnieniem i stratami pakietów.

Docelowe badania będą obejmowały trzy rozmiary zasobów, dwa poziomy współbieżności oraz większą liczbę powtórzeń pomiarów.

Analizie poddane zostaną przede wszystkim TTFB, całkowity czas transferu, przepustowość oraz wykorzystanie CPU. Dodatkowo uwzględnione zostaną parametry połączenia, takie jak RTT, oraz liczba błędów i nieudanych żądań.

Infrastruktura będzie automatyzowana z wykorzystaniem Terraform.

Przygotowana lokalnie macierz YAML i mechanizm automatycznego konfigurowania tc/netem zostaną wykorzystane jako podstawa do uruchamiania scenariuszy pomiarowych w Azure. Konieczne będzie jednak dostosowanie konfiguracji do rzeczywistych interfejsów sieciowych maszyn wirtualnych oraz uwzględnienie kierunku ruchu i wpływu reguł na RTT.

**Skrótowy plan analizy i wizualizacji zebranych danych:**

- Python i Pandas – odczyt, porządkowanie i agregowanie danych CSV;
- NumPy i SciPy – obliczenia statystyczne;
- Matplotlib – generowanie wykresów porównawczych;
- wykresy pudełkowe – rozkład czasów TTFB i transferu;
- wykresy liniowe – wpływ opóźnienia i utraty pakietów;
- wykresy słupkowe – porównanie przepustowości i wykorzystania CPU.

### 7. Podsumowanie

W ramach badania pilotażowego przygotowano działające lokalne środowisko testowe obsługujące HTTP/2 i HTTP/3 oraz opracowano skrypt automatyzujący pomiary i zapisujący wyniki do CSV.

Przeprowadzona weryfikacja potwierdziła poprawność wykonywania żądań, rejestrowania metryk, kontroli kodów HTTP i rozmiarów pobieranych zasobów. Skrypt został rozszerzony o zewnętrzną konfigurację YAML oraz automatyczne zarządzanie trzema scenariuszami tc/netem, w tym resetowanie parametrów sieciowych po zakończeniu scenariusza i w przypadku przerwania działania programu.

W pełnym lokalnym teście integracyjnym uzyskano 486 poprawnych rekordów pomiarowych bez błędów. Potwierdzono również prawidłowe przywracanie domyślnej konfiguracji interfejsu sieciowego.

Badanie pilotażowe zakończyło się pomyślną weryfikacją techniczną przygotowanej procedury. Nie pozwala ono jednak na wyciąganie wniosków o przewadze wydajnościowej HTTP/2 lub HTTP/3. Przygotowana infrastruktura i skrypt stanowią podstawę do rozpoczęcia właściwych badań w środowisku chmury publicznej.
