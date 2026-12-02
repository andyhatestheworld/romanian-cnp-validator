// Cross-check runner for the Java package. See run.sh.
//   java -cp packages/java/target/classes scripts/cross-check/RunJava.java validate CORPUS_FILE YYYY-MM-DD
//   java -cp packages/java/target/classes scripts/cross-check/RunJava.java generate COUNT YYYY-MM-DD
import io.github.andyhatestheworld.cnp.Cnp;
import io.github.andyhatestheworld.cnp.CnpInfo;
import io.github.andyhatestheworld.cnp.County;
import io.github.andyhatestheworld.cnp.GenerateOptions;
import io.github.andyhatestheworld.cnp.Sex;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.List;
import java.util.Random;

public class RunJava {
    public static void main(String[] args) throws IOException {
        String mode = args[0];
        LocalDate reference = LocalDate.parse(args[2]);
        StringBuilder out = new StringBuilder();
        if (mode.equals("validate")) {
            String text = Files.readString(Path.of(args[1]), StandardCharsets.UTF_8);
            String[] lines = text.split("\n", -1);
            for (int n = 0; n < lines.length - 1; n++) {
                String c = lines[n];
                var r = Cnp.validate(c, reference);
                if (!r.valid()) {
                    out.append(c).append('|').append(r.error().name()).append('\n');
                    continue;
                }
                CnpInfo i = Cnp.parse(c, reference).orElseThrow();
                out.append(c).append("|OK|").append(i.sex() == Sex.MALE ? "male" : "female").append('|')
                        .append(i.birthDate()).append('|').append(i.age()).append('|')
                        .append(i.centuryInferred() ? 1 : 0).append('|').append(i.resident() ? 1 : 0).append('|')
                        .append(i.county().code()).append('|').append(i.sequence()).append('|')
                        .append(i.controlDigit()).append('\n');
            }
        } else {
            Random random = new Random(6);
            List<String> codes = Cnp.counties().stream().map(County::code).toList();
            int count = Integer.parseInt(args[1]);
            for (int k = 0; k < count; k++) {
                try {
                    out.append(Cnp.generate(GenerateOptions.builder()
                            .sex(k % 2 == 1 ? Sex.FEMALE : Sex.MALE)
                            .minAge(k % 40)
                            .maxAge(k % 40 + 5 + k % 90)
                            .county(k % 5 == 0 ? codes.get(k % codes.size()) : null)
                            .resident(k % 3 == 0)
                            .referenceDate(reference)
                            .random(random)
                            .build())).append('\n');
                } catch (IllegalArgumentException e) {
                    // a combination that cannot exist (e.g. sector 47 for a 20-year-old)
                }
            }
        }
        System.out.write(out.toString().getBytes(StandardCharsets.UTF_8));
        System.out.flush();
    }
}
