// Cross-check runner for the Swift package. See ../run.sh.
//
//   cnp-cross-check validate CORPUS_FILE YYYY-MM-DD
//   cnp-cross-check generate COUNT YYYY-MM-DD
import Foundation
import RomanianCnpValidator

let args = CommandLine.arguments
let (mode, arg) = (args[1], args[2])
guard let reference = CnpDate(iso: args[3]) else { fatalError("bad reference date") }
var out = ""

if mode == "validate" {
    let data = FileManager.default.contents(atPath: arg)!
    var lines = String(decoding: data, as: UTF8.self).split(separator: "\n", omittingEmptySubsequences: false)
    lines.removeLast()
    for line in lines {
        let c = String(line)
        do {
            let i = try Cnp.parse(c, at: reference)
            out += "\(c)|OK|\(i.sex)|\(i.birthDate)|\(i.age)|\(i.centuryInferred ? 1 : 0)|\(i.resident ? 1 : 0)|"
                + "\(i.county.code)|\(i.sequence)|\(i.controlDigit)\n"
        } catch let error as CnpError {
            out += "\(c)|\(error.code)\n"
        }
    }
} else {
    var rng = SplitMix64(seed: 9)
    let codes = Cnp.counties.map(\.code)
    for k in 0..<Int(arg)! {
        var o = GenerateOptions(referenceDate: reference)
        o.sex = k % 2 == 1 ? .female : .male
        o.minAge = k % 40
        o.maxAge = k % 40 + 5 + k % 90
        if k % 5 == 0 { o.county = codes[k % codes.count] }
        o.resident = k % 3 == 0
        if let cnp = try? Cnp.generate(o, using: &rng) {
            out += cnp + "\n"
        } // else: a combination that cannot exist (e.g. sector 47 for a 20-year-old)
    }
}
FileHandle.standardOutput.write(out.data(using: .utf8)!)
