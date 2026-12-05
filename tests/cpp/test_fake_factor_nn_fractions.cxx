// Test of fakefactors::xyh::FakeFactor with the fractions of an NN model read
// from their own file (fractions_<prefix><ch>.json.gz), next to the inclusive
// fake factor of the same leg, as the fake-factor friend computes both.
//
// Usage: test_fake_factor_nn_fractions <plan file>
//
// The plan (written by tests/test_cpp_runtime.py from ff_payloads.read_legs and
// read_nn_legs) lists the legs: files, fractions, the fake factor of each
// process, the corrections, the input columns of every slot (0 the fractions,
// then the fake factors, then the corrections) and of the NN fractions, the
// syst keys to evaluate and the rows. The class of the NN model is an int
// column, as the NN classifier friend writes it, every other input a float
// column; every input vector is built with fakefactors::BuildFloatVector.
// For every leg and every configuration (nominal, then each syst key on its
// own, set in the inclusive and the NN set alike, as one friend shift does),
// it prints the type of the class column and one line per row:
//
//   value <leg> <configuration> <row> <inclusive raw> <inclusive corrected>
//         <NN raw> <NN corrected>
//
// with nine significant digits (a float round trip); the test compares them
// with correctionlib in Python.

#include "fakefactors.hxx"

#include "utility/CorrectionManager.hxx"

#include <ROOT/RDataFrame.hxx>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

struct Leg {
    std::string label;
    std::string ff_file, corr_file, fraction_file, fraction;
    std::vector<std::string> processes, ff_names;
    std::vector<std::string> corr_processes, corr_names;
    std::vector<int> corr_compound;
    std::string class_column;
    std::vector<std::string> columns;            // float columns
    std::vector<std::vector<std::string>> slots; // inclusive input columns
    std::vector<std::string> nn_fractions;       // NN fraction input columns
    std::vector<std::pair<std::size_t, std::string>> variations;
    std::vector<int> classes;
    std::vector<std::vector<float>> rows; // the float columns of each row
};

std::vector<std::string> words(std::istringstream &in) {
    std::vector<std::string> result;
    std::string word;
    while (in >> word) {
        result.push_back(word);
    }
    return result;
}

std::vector<Leg> read_plan(const std::string &path) {
    std::ifstream file(path);
    if (!file) {
        throw std::runtime_error("cannot read the plan " + path);
    }
    std::vector<Leg> legs;
    std::string line;
    while (std::getline(file, line)) {
        std::istringstream in(line);
        std::string tag;
        in >> tag;
        if (tag.empty()) {
            continue;
        }
        if (tag == "leg") {
            legs.emplace_back();
            in >> legs.back().label;
            continue;
        }
        Leg &leg = legs.back();
        if (tag == "ff_file") {
            in >> leg.ff_file;
        } else if (tag == "corr_file") {
            in >> leg.corr_file;
        } else if (tag == "fraction_file") {
            in >> leg.fraction_file;
        } else if (tag == "fraction") {
            in >> leg.fraction;
        } else if (tag == "process") {
            std::string process, name;
            in >> process >> name;
            leg.processes.push_back(process);
            leg.ff_names.push_back(name);
        } else if (tag == "correction") {
            std::string process, name;
            int compound;
            in >> process >> name >> compound;
            leg.corr_processes.push_back(process);
            leg.corr_names.push_back(name);
            leg.corr_compound.push_back(compound);
        } else if (tag == "class_column") {
            in >> leg.class_column;
        } else if (tag == "columns") {
            leg.columns = words(in);
        } else if (tag == "slot") {
            std::size_t slot;
            in >> slot;
            if (leg.slots.size() != slot) {
                throw std::runtime_error("slots out of order: " + line);
            }
            leg.slots.push_back(words(in));
        } else if (tag == "nn_fractions") {
            leg.nn_fractions = words(in);
        } else if (tag == "variation") {
            std::size_t slot;
            std::string key;
            in >> slot >> key;
            leg.variations.emplace_back(slot, key);
        } else if (tag == "row") {
            int cls;
            in >> cls;
            std::vector<float> values(leg.columns.size());
            for (auto &value : values) {
                in >> value;
            }
            if (!in) {
                throw std::runtime_error("short row: " + line);
            }
            leg.classes.push_back(cls);
            leg.rows.push_back(values);
        } else {
            throw std::runtime_error("unknown plan line: " + line);
        }
    }
    return legs;
}

std::string slot_column(std::size_t slot) {
    return "ff_in_" + std::to_string(slot);
}

void run_leg(correctionManager::CorrectionManager &mgr, const Leg &leg) {
    const std::size_t n_p = leg.processes.size();
    const std::size_t n_slots = 1 + n_p + leg.corr_names.size();
    if (leg.slots.size() != n_slots || leg.rows.empty()) {
        throw std::runtime_error(leg.label + ": " +
                                 std::to_string(leg.slots.size()) +
                                 " slots of " + std::to_string(n_slots) + ", " +
                                 std::to_string(leg.rows.size()) + " rows");
    }

    // the columns of the rows: the class as int, every other input as float
    ROOT::RDataFrame frame(leg.rows.size());
    ROOT::RDF::RNode node = frame;
    const auto classes = leg.classes;
    node = node.Define(leg.class_column,
                       [classes](ULong64_t entry) { return classes.at(entry); },
                       {"rdfentry_"});
    for (std::size_t c = 0; c < leg.columns.size(); ++c) {
        const auto rows = leg.rows;
        node = node.Define(
            leg.columns[c],
            [rows, c](ULong64_t entry) { return rows.at(entry).at(c); },
            {"rdfentry_"});
    }
    // the input vectors of the friend: the inclusive slots and the NN fractions
    for (std::size_t slot = 0; slot < n_slots; ++slot) {
        node = fakefactors::BuildFloatVector(node, slot_column(slot),
                                             leg.slots[slot]);
    }
    node = fakefactors::BuildFloatVector(node, "nn_ff_in_0", leg.nn_fractions);
    std::vector<std::string> raw_inputs, all_inputs, nn_raw_inputs,
        nn_all_inputs;
    for (std::size_t slot = 0; slot < n_slots; ++slot) {
        const std::string column = slot == 0 ? "nn_ff_in_0" : slot_column(slot);
        all_inputs.push_back(slot_column(slot));
        nn_all_inputs.push_back(column);
        if (slot <= n_p) {
            raw_inputs.push_back(slot_column(slot));
            nn_raw_inputs.push_back(column);
        }
    }

    // nominal, then every syst key on its own
    std::vector<std::vector<std::string>> configurations(
        1, std::vector<std::string>(n_slots, "nominal"));
    for (const auto &[slot, key] : leg.variations) {
        configurations.push_back(std::vector<std::string>(n_slots, "nominal"));
        configurations.back().at(slot) = key;
    }
    using Values = ROOT::RDF::RResultPtr<std::vector<float>>;
    std::vector<std::vector<Values>> results;
    for (std::size_t k = 0; k < configurations.size(); ++k) {
        const auto &syst = configurations[k];
        const std::vector<std::string> ff_syst(syst.begin() + 1,
                                               syst.begin() + 1 + n_p);
        const std::vector<std::string> corr_syst(syst.begin() + 1 + n_p,
                                                 syst.end());
        const std::string suffix = "_" + std::to_string(k);
        node = fakefactors::xyh::FakeFactor(
            node, mgr, "raw" + suffix, raw_inputs, leg.processes, leg.ff_file,
            leg.ff_names, leg.fraction, "", {}, {}, {}, ff_syst, syst[0], {});
        node = fakefactors::xyh::FakeFactor(
            node, mgr, "corrected" + suffix, all_inputs, leg.processes,
            leg.ff_file, leg.ff_names, leg.fraction, leg.corr_file,
            leg.corr_names, leg.corr_processes, leg.corr_compound, ff_syst,
            syst[0], corr_syst);
        node = fakefactors::xyh::FakeFactor(
            node, mgr, "nn_raw" + suffix, nn_raw_inputs, leg.processes,
            leg.ff_file, leg.ff_names, leg.fraction_file, leg.fraction, "", {},
            {}, {}, ff_syst, syst[0], {});
        node = fakefactors::xyh::FakeFactor(
            node, mgr, "nn_corrected" + suffix, nn_all_inputs, leg.processes,
            leg.ff_file, leg.ff_names, leg.fraction_file, leg.fraction,
            leg.corr_file, leg.corr_names, leg.corr_processes,
            leg.corr_compound, ff_syst, syst[0], corr_syst);
        results.push_back({node.Take<float>("raw" + suffix),
                           node.Take<float>("corrected" + suffix),
                           node.Take<float>("nn_raw" + suffix),
                           node.Take<float>("nn_corrected" + suffix)});
    }
    std::cout << std::setprecision(9);
    std::cout << "class_type " << leg.label << " "
              << node.GetColumnType(leg.class_column) << "\n";
    for (std::size_t k = 0; k < configurations.size(); ++k) {
        for (std::size_t row = 0; row < leg.rows.size(); ++row) {
            std::cout << "value " << leg.label << " " << k << " " << row;
            for (auto &values : results[k]) {
                std::cout << " " << values->at(row);
            }
            std::cout << "\n";
        }
    }
    std::cout << "done " << leg.label << " " << configurations.size()
              << " configurations x " << leg.rows.size() << " rows"
              << std::endl;
}

} // namespace

int main(int argc, char **argv) {
    if (argc != 2) {
        std::cerr << "usage: " << argv[0] << " <plan file>" << std::endl;
        return 2;
    }
    correctionManager::CorrectionManager mgr;
    const auto legs = read_plan(argv[1]);
    if (legs.empty()) {
        std::cerr << "no legs in the plan" << std::endl;
        return 1;
    }
    for (const auto &leg : legs) {
        run_leg(mgr, leg);
    }
    return 0;
}
