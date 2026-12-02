// Terminal playground for the Java package. Uses the compiled classes from packages/java.
//
// Build once, then run this file directly (Java 17+ runs a single source file without javac):
//
//     cd packages/java && ./mvnw -q compile && cd ../..
//     java -cp packages/java/target/classes examples/java/Playground.java                     interactive menu
//     java -cp packages/java/target/classes examples/java/Playground.java validate 1900101120013
//     java -cp packages/java/target/classes examples/java/Playground.java generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//     java -cp packages/java/target/classes examples/java/Playground.java test vectors
//     java -cp packages/java/target/classes examples/java/Playground.java test mine             # runs examples/java/my_tests.txt
//     java -cp packages/java/target/classes examples/java/Playground.java test stress --count=20000
//
// The test commands exit with code 1 when a test fails.

import io.github.andyhatestheworld.cnp.Cnp;
import io.github.andyhatestheworld.cnp.CnpInfo;
import io.github.andyhatestheworld.cnp.County;
import io.github.andyhatestheworld.cnp.GenerateOptions;
import io.github.andyhatestheworld.cnp.Sex;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Playground {

    record Outcome(String name, String input, boolean passed, String details) {
    }

    static final PrintStream OUT = new PrintStream(System.out, true, StandardCharsets.UTF_8); // county names have diacritics
    static final BufferedReader IN = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
    static Path root;

    public static void main(String[] args) throws IOException {
        root = findRoot();
        List<String> positional = new ArrayList<>();
        Map<String, String> opt = new HashMap<>();
        for (String a : args) {
            if (a.startsWith("--")) {
                int eq = a.indexOf('=');
                opt.put(eq < 0 ? a.substring(2) : a.substring(2, eq), eq < 0 ? "true" : a.substring(eq + 1));
            } else if (a.equals("-v")) {
                opt.put("verbose", "true");
            } else {
                positional.add(a);
            }
        }
        boolean verbose = opt.containsKey("verbose");
        int code;
        try {
            LocalDate date = opt.containsKey("date") ? parseDate(opt.get("date")) : null;
            if (positional.isEmpty()) {
                code = menu();
            } else if (positional.get(0).equals("validate")) {
                for (String cnp : positional.subList(1, positional.size())) check(cnp, date);
                code = 0;
            } else if (positional.get(0).equals("generate")) {
                var o = GenerateOptions.builder()
                        .sex(switch (opt.getOrDefault("sex", "")) {
                            case "male" -> Sex.MALE;
                            case "female" -> Sex.FEMALE;
                            default -> null;
                        })
                        .birthDate(opt.containsKey("birth-date") ? parseDate(opt.get("birth-date")) : null)
                        .minAge(Integer.parseInt(opt.getOrDefault("min-age", "0")))
                        .maxAge(Integer.parseInt(opt.getOrDefault("max-age", "100")))
                        .county(opt.get("county"))
                        .resident(opt.containsKey("resident"))
                        .referenceDate(date)
                        .random(opt.containsKey("seed") ? new Random(Long.parseLong(opt.get("seed"))) : null)
                        .build();
                int count = Integer.parseInt(opt.getOrDefault("count", "1"));
                for (int i = 0; i < count; i++) OUT.println(Cnp.generate(o));
                code = 0;
            } else if (positional.get(0).equals("test") && positional.size() >= 2) {
                code = switch (positional.get(1)) {
                    case "vectors" -> testVectors(verbose);
                    case "mine" -> testMine(positional.size() > 2 ? Path.of(positional.get(2))
                            : root.resolve("examples/java/my_tests.txt"), date, verbose);
                    case "stress" -> testStress(Integer.parseInt(opt.getOrDefault("count", "10000")),
                            opt.containsKey("seed") ? Long.parseLong(opt.get("seed")) : null);
                    default -> usage();
                };
            } else {
                code = usage();
            }
        } catch (IllegalArgumentException e) {
            OUT.println("Error: " + e.getMessage());
            code = 1;
        } catch (EndOfInput e) {
            OUT.println();
            code = 130;
        }
        System.exit(code);
    }

    // ---- helpers ------------------------------------------------------------------------

    static Path findRoot() {
        Path dir = Path.of("").toAbsolutePath();
        while (dir != null && !Files.exists(dir.resolve("spec/test-vectors.json"))) dir = dir.getParent();
        return dir != null ? dir : Path.of("").toAbsolutePath();
    }

    static LocalDate parseDate(String text) {
        try {
            if (!text.matches("\\d{4}-\\d{2}-\\d{2}")) throw new DateTimeParseException("format", text, 0);
            return LocalDate.parse(text);
        } catch (DateTimeParseException e) {
            throw new IllegalArgumentException("date must be a real date in YYYY-MM-DD format, got \"" + text + "\"");
        }
    }

    static String lower(boolean b) {
        return b ? "true" : "false";
    }

    static String sexText(Sex s) {
        return s == Sex.MALE ? "male" : "female";
    }

    static void check(String cnp, LocalDate reference) {
        var result = Cnp.validate(cnp, reference);
        if (!result.valid()) {
            OUT.println(cnp + ": INVALID (" + result.error().name() + ") " + result.message());
            return;
        }
        CnpInfo i = Cnp.parse(cnp, reference).orElseThrow();
        County c = i.county();
        OUT.println(cnp + ": VALID");
        var rows = new LinkedHashMap<String, String>();
        rows.put("sex", sexText(i.sex()));
        rows.put("birth date", i.birthDate().toString());
        rows.put("age", String.valueOf(i.age()));
        rows.put("century inferred", lower(i.centuryInferred()));
        rows.put("resident", lower(i.resident()));
        rows.put("county", c.code() + " - " + c.name() + " (" + c.iso().orElse("no ISO code") + ", "
                + c.type().name().toLowerCase() + ")");
        rows.put("sequence", String.format("%03d", i.sequence()));
        rows.put("control digit", String.valueOf(i.controlDigit()));
        rows.forEach((label, value) -> OUT.printf("  %-17s %s%n", label, value));
    }

    static List<String> compareFields(CnpInfo info, Map<String, String> expected) {
        Map<String, String> actual = Map.of(
                "sex", sexText(info.sex()),
                "birthDate", info.birthDate().toString(),
                "age", String.valueOf(info.age()),
                "county", info.county().code(),
                "countyCode", info.county().code(),
                "resident", lower(info.resident()),
                "centuryInferred", lower(info.centuryInferred()),
                "sequence", String.valueOf(info.sequence()));
        Map<String, String> aliases = Map.of("birth_date", "birthDate", "century_inferred", "centuryInferred",
                "county_code", "countyCode");
        List<String> problems = new ArrayList<>();
        expected.forEach((rawKey, value) -> {
            String key = aliases.getOrDefault(rawKey, rawKey);
            String got = actual.get(key);
            if (got == null) problems.add(key + ": unknown field");
            else if (!got.equals(value) && !got.equals(value.toLowerCase())) {
                problems.add(key + ": expected " + value + ", got " + got);
            }
        });
        return problems;
    }

    static Outcome runCase(String name, String cnp, String expected, Map<String, String> fields, LocalDate reference) {
        var result = Cnp.validate(cnp, reference);
        if (expected.equals("valid")) {
            if (!result.valid()) return new Outcome(name, cnp, false, "expected valid, got " + result.error().name());
            var problems = compareFields(Cnp.parse(cnp, reference).orElseThrow(), fields);
            return new Outcome(name, cnp, problems.isEmpty(), String.join("; ", problems));
        }
        if (result.valid()) return new Outcome(name, cnp, false, "expected " + expected + ", but the CNP is valid");
        String got = result.error().name();
        return got.equals(expected) ? new Outcome(name, cnp, true, "")
                : new Outcome(name, cnp, false, "expected " + expected + ", got " + got);
    }

    static int report(List<Outcome> outcomes, boolean verbose) {
        boolean shown = false;
        int failed = 0;
        for (Outcome o : outcomes) {
            if (!o.passed()) failed++;
            if (!verbose && o.passed()) continue;
            shown = true;
            OUT.printf("%s  %-15s %s%n", o.passed() ? "PASS" : "FAIL", o.input(), o.name());
            if (!o.details().isEmpty()) OUT.println("      " + o.details());
        }
        if (shown) OUT.println();
        OUT.println(failed > 0 ? "FAIL: " + failed + " of " + outcomes.size() + " tests failed."
                : "PASS: all " + outcomes.size() + " tests passed.");
        return failed > 0 ? 1 : 0;
    }

    // ---- tests ------------------------------------------------------------------------------

    /** Reads spec/test-vectors.json with a few regular expressions (the format is fixed and flat). */
    static int testVectors(boolean verbose) throws IOException {
        String json = Files.readString(root.resolve("spec/test-vectors.json"));
        Matcher refMatch = Pattern.compile("\"referenceDate\":\\s*\"([^\"]+)\"").matcher(json);
        if (!refMatch.find()) throw new IllegalArgumentException("referenceDate not found in spec/test-vectors.json");
        LocalDate reference = LocalDate.parse(refMatch.group(1));
        List<Outcome> outcomes = new ArrayList<>();

        String valid = json.substring(json.indexOf("\"valid\""), json.indexOf("\"invalid\""));
        Matcher v = Pattern.compile("\"cnp\":\\s*\"([^\"]*)\",\\s*\"description\":\\s*\"([^\"]*)\",\\s*\"expected\":\\s*\\{([^}]*)\\}")
                .matcher(valid);
        while (v.find()) {
            Map<String, String> fields = new HashMap<>();
            Matcher f = Pattern.compile("\"(\\w+)\":\\s*\"?([^\",\\s]+)\"?").matcher(v.group(3));
            while (f.find()) fields.put(f.group(1), f.group(2));
            outcomes.add(runCase(v.group(2), v.group(1), "valid", fields, reference));
        }
        String invalid = json.substring(json.indexOf("\"invalid\""));
        Matcher iv = Pattern.compile("\"cnp\":\\s*\"([^\"]*)\",\\s*\"description\":\\s*\"([^\"]*)\",\\s*\"error\":\\s*\"([^\"]+)\"")
                .matcher(invalid);
        while (iv.find()) {
            Outcome o = runCase(iv.group(2) + " (" + iv.group(3) + ")", iv.group(1), iv.group(3), Map.of(), reference);
            outcomes.add(new Outcome(o.name(), "'" + iv.group(1) + "'", o.passed(), o.details()));
        }
        OUT.println("Shared test vectors (reference date " + reference + ")\n");
        return report(outcomes, verbose);
    }

    static int testMine(Path path, LocalDate referenceDate, boolean verbose) throws IOException {
        if (!Files.exists(path)) {
            OUT.println(path + " not found.");
            return 1;
        }
        LocalDate reference = referenceDate != null ? referenceDate : LocalDate.now();
        List<Outcome> outcomes = new ArrayList<>();
        int number = 0;
        for (String raw : Files.readAllLines(path)) {
            number++;
            String[] parts = raw.trim().split("\\s+");
            if (parts[0].isEmpty() || parts[0].startsWith("#")) continue;
            String expected = parts.length > 1 ? parts[1] : "valid";
            Map<String, String> fields = new HashMap<>();
            List<String> unreadable = new ArrayList<>();
            for (int i = 2; i < parts.length; i++) {
                int eq = parts[i].indexOf('=');
                if (eq > 0) fields.put(parts[i].substring(0, eq), parts[i].substring(eq + 1));
                else unreadable.add(parts[i]);
            }
            String name = "line " + number + ": "
                    + (parts.length > 1 ? String.join(" ", List.of(parts).subList(1, parts.length)) : "valid");
            if (!unreadable.isEmpty()) {
                outcomes.add(new Outcome(name, parts[0], false, "cannot read \"" + String.join(" ", unreadable) + "\", use key=value"));
                continue;
            }
            outcomes.add(runCase(name, parts[0], expected, fields, reference));
        }
        if (outcomes.isEmpty()) {
            OUT.println("No tests to run.");
            return 0;
        }
        OUT.println("Your tests from " + path.getFileName() + " (reference date " + reference + ")\n");
        return report(outcomes, verbose);
    }

    static int testStress(int count, Long seed) {
        Random random = seed != null ? new Random(seed) : new Random();
        LocalDate reference = LocalDate.now();
        List<String> codes = Cnp.counties().stream().map(County::code).filter(c -> !c.equals("47") && !c.equals("48")).toList();
        List<Outcome> failures = new ArrayList<>();
        long started = System.nanoTime();
        for (int i = 0; i < count && failures.size() < 20; i++) {
            Sex sex = random.nextInt(2) == 0 ? Sex.MALE : Sex.FEMALE;
            boolean resident = random.nextInt(4) == 0;
            String county = codes.get(random.nextInt(codes.size()));
            String options = "sex=" + sexText(sex) + " resident=" + lower(resident) + " county=" + county + " age=18-80";
            String cnp;
            try {
                cnp = Cnp.generate(GenerateOptions.builder().sex(sex).resident(resident).county(county)
                        .minAge(18).maxAge(80).referenceDate(reference).random(random).build());
            } catch (IllegalArgumentException e) {
                failures.add(new Outcome(options, "(none)", false, e.getMessage()));
                continue;
            }
            var info = Cnp.parse(cnp, reference);
            List<String> problems = new ArrayList<>();
            if (info.isEmpty()) {
                problems.add(Cnp.validate(cnp, reference).error().name());
            } else {
                problems.addAll(compareFields(info.get(), Map.of("sex", sexText(sex), "resident", lower(resident), "county", county)));
                int age = info.get().age();
                if (age < 18 || age > 80) problems.add("age " + age + " outside 18-80");
            }
            if (!problems.isEmpty()) failures.add(new Outcome(options, cnp, false, String.join("; ", problems)));
        }
        long ms = (System.nanoTime() - started) / 1_000_000;
        if (failures.isEmpty()) {
            OUT.println("PASS: " + count + " generated CNPs, all valid and matching their options (" + ms + " ms).");
            return 0;
        }
        report(failures, false);
        return 1;
    }

    // ---- interactive menu -------------------------------------------------------------------

    static final class EndOfInput extends RuntimeException {
        private static final long serialVersionUID = 1L;
    }

    static String ask(String prompt, String fallback) {
        OUT.print(fallback.isEmpty() ? prompt + ": " : prompt + " [" + fallback + "]: ");
        OUT.flush();
        String line;
        try {
            line = IN.readLine();
        } catch (IOException e) {
            line = null;
        }
        if (line == null) throw new EndOfInput();
        line = line.trim();
        return line.isEmpty() ? fallback : line;
    }

    interface Action {
        void run() throws IOException;
    }

    static int menu() throws IOException {
        Map<String, Action> actions = new LinkedHashMap<>();
        actions.put("Validate & parse a CNP", () -> check(ask("CNP", ""), null));
        actions.put("Generate CNPs", () -> {
            String sex = ask("Sex (male/female, empty = any)", "");
            var b = GenerateOptions.builder()
                    .sex(sex.equals("male") ? Sex.MALE : sex.equals("female") ? Sex.FEMALE : null)
                    .minAge(Integer.parseInt(ask("Minimum age", "0")))
                    .maxAge(Integer.parseInt(ask("Maximum age", "100")));
            String county = ask("County code (empty = any)", "");
            if (!county.isEmpty()) b.county(county);
            b.resident(ask("Foreign resident? (y/n)", "n").startsWith("y"));
            int count = Integer.parseInt(ask("How many", "5"));
            var o = b.build();
            for (int i = 0; i < count; i++) OUT.println(Cnp.generate(o));
        });
        actions.put("Run the shared test vectors", () -> testVectors(true));
        actions.put("Run your own tests (my_tests.txt)", () -> testMine(root.resolve("examples/java/my_tests.txt"), null, true));
        actions.put("Run the generator stress test", () -> testStress(Integer.parseInt(ask("How many", "10000")), null));
        List<String> labels = new ArrayList<>(actions.keySet());

        OUT.println("Romanian CNP Validator: Java playground");
        while (true) {
            OUT.println();
            for (int i = 0; i < labels.size(); i++) OUT.println("  " + (i + 1) + ". " + labels.get(i));
            OUT.println("  q. Quit\n");
            String choice = ask("Choose", "").toLowerCase();
            if (choice.equals("q") || choice.equals("quit") || choice.equals("exit")) return 0;
            int n;
            try {
                n = Integer.parseInt(choice);
            } catch (NumberFormatException e) {
                n = -1;
            }
            if (n < 1 || n > labels.size()) {
                OUT.println("Unknown choice.");
                continue;
            }
            OUT.println();
            try {
                actions.get(labels.get(n - 1)).run();
            } catch (IllegalArgumentException e) {
                OUT.println("Error: " + e.getMessage());
            }
        }
    }

    static int usage() {
        OUT.println("""
                Usage (prefix with: java -cp packages/java/target/classes examples/java/Playground.java):
                  (no command)                                    interactive menu
                  validate CNP [CNP ...] [--date=YYYY-MM-DD]
                  generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
                           [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
                  test vectors [-v]
                  test mine [FILE] [--date=YYYY-MM-DD] [-v]
                  test stress [--count=N] [--seed=N]""");
        return 2;
    }
}
