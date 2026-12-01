//
//  FoodPresetPickerView.swift
//  Fiture
//

import SwiftUI

/// 定番メニューから選ぶ
struct FoodPresetPickerView: View {
    let onSelect: (FoodPreset) -> Void
    @Environment(\.dismiss) private var dismiss
    @State private var query = ""
    @State private var categoryID: String?

    private let catalog = FoodPresetCatalog.bundled

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    categoryChips
                    let foods = catalog.search(query, in: categoryID)
                    if foods.isEmpty {
                        VStack(spacing: 6) {
                            Text("🔍").font(.system(size: 32))
                            Text("見つからなかったよ")
                                .font(FitureTheme.rounded(14, .bold))
                                .foregroundColor(FitureTheme.ink)
                            Text("記録画面で自由に入力できます")
                                .font(FitureTheme.rounded(12))
                                .foregroundColor(FitureTheme.subInk)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 30)
                    } else {
                        LazyVStack(spacing: 10) {
                            ForEach(foods) { food in
                                Button {
                                    onSelect(food)
                                    dismiss()
                                } label: {
                                    row(food)
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }
                    sourceNote
                }
                .padding(.horizontal, 18)
                .padding(.bottom, 24)
            }
            .fitureScreenBackground()
            .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always), prompt: "例: からあげ")
            .navigationTitle("定番から選ぶ")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("閉じる") { dismiss() }
                }
            }
        }
    }

    private var categoryChips: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                chip(title: "すべて", emoji: "✨", id: nil)
                ForEach(catalog.categories) { category in
                    chip(title: category.name, emoji: category.emoji, id: category.id)
                }
            }
            .padding(.vertical, 4)
        }
    }

    private func chip(title: String, emoji: String, id: String?) -> some View {
        let isSelected = categoryID == id
        return Button {
            withAnimation(.spring(response: 0.3, dampingFraction: 0.75)) { categoryID = id }
        } label: {
            HStack(spacing: 4) {
                Text(emoji)
                Text(title)
                    .font(FitureTheme.rounded(13, .heavy))
            }
            .foregroundColor(isSelected ? .white : FitureTheme.ink)
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(Capsule().fill(isSelected ? FitureTheme.coral : Color.white))
            .shadow(color: FitureTheme.coral.opacity(0.08), radius: 4, y: 2)
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    private func row(_ food: FoodPreset) -> some View {
        HStack(spacing: 10) {
            VStack(alignment: .leading, spacing: 5) {
                Text(food.name)
                    .font(FitureTheme.rounded(15, .bold))
                    .foregroundColor(FitureTheme.ink)
                Text(food.portion)
                    .font(FitureTheme.rounded(11, .semibold))
                    .foregroundColor(FitureTheme.subInk)
                HStack(spacing: 4) {
                    MacroChip(macro: .protein, grams: food.protein)
                    MacroChip(macro: .fat, grams: food.fat)
                    MacroChip(macro: .carbs, grams: food.carbs)
                }
            }
            Spacer(minLength: 4)
            VStack(alignment: .trailing, spacing: 0) {
                Text(NutritionFormat.kcal(food.calories))
                    .font(FitureTheme.rounded(20, .heavy))
                    .foregroundColor(FitureTheme.ink)
                Text("kcal")
                    .font(FitureTheme.rounded(10, .bold))
                    .foregroundColor(FitureTheme.subInk)
            }
            Image(systemName: "plus.circle.fill")
                .font(.system(size: 24))
                .foregroundColor(FitureTheme.coral)
        }
        .cuteCard(padding: 14)
        .accessibilityElement(children: .combine)
    }

    private var sourceNote: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("出典: \(catalog.source)")
            Text(catalog.note)
            Link("文部科学省のページを開く", destination: catalog.sourceURL)
                .foregroundColor(.blue)
        }
        .font(FitureTheme.rounded(11))
        .foregroundColor(FitureTheme.subInk)
        .padding(.top, 6)
    }
}

#Preview {
    FoodPresetPickerView { _ in }
}
