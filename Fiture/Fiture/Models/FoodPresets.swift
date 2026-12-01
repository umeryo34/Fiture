//
//  FoodPresets.swift
//  Fiture
//
//  定番メニュー（Resources/FoodPresets.json）。
//  JSON は Tools/FoodPresets/make_food_presets.py で日本食品標準成分表から作る
//

import Foundation

struct FoodPreset: Codable, Identifiable, Hashable {
    let id: String
    let name: String
    /// 検索用の読み（ひらがな、空白区切りで複数）
    var reading: String?
    /// 量の目安（例: 茶碗1杯 150g）
    let portion: String
    let calories: Double
    let protein: Double
    let fat: Double
    let carbs: Double
    /// 成分表に無いものを手で足したときの出典（成分表由来なら nil）
    var source: String?
}

struct FoodPresetCategory: Codable, Identifiable, Hashable {
    let id: String
    let name: String
    let emoji: String
    let foods: [FoodPreset]
}

struct FoodPresetCatalog: Codable {
    let source: String
    let sourceURL: URL
    let note: String
    let categories: [FoodPresetCategory]

    /// アプリに同梱した JSON。読めなければ空にする
    static let bundled: FoodPresetCatalog = {
        guard let url = Bundle.main.url(forResource: "FoodPresets", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let catalog = try? JSONDecoder().decode(FoodPresetCatalog.self, from: data) else {
            return FoodPresetCatalog(
                source: "",
                sourceURL: URL(string: "https://www.mext.go.jp/a_menu/syokuhinseibun/mext_00001.html")!,
                note: "",
                categories: []
            )
        }
        return catalog
    }()

    func search(_ query: String, in categoryID: String?) -> [FoodPreset] {
        let categories = categoryID.map { id in self.categories.filter { $0.id == id } } ?? self.categories
        let foods = categories.flatMap(\.foods)
        let trimmed = query.trimmingCharacters(in: .whitespaces)
        guard !trimmed.isEmpty else { return foods }
        let key = Self.normalize(trimmed)
        return foods.filter {
            Self.normalize($0.name).contains(key) || Self.normalize($0.reading ?? "").contains(key)
        }
    }

    /// ひらがな・カタカナの違いを無視して探せるようにする
    private static func normalize(_ text: String) -> String {
        (text.applyingTransform(.hiraganaToKatakana, reverse: false) ?? text).lowercased()
    }
}
