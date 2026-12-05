import SwiftUI

struct ContentView: View {
    @EnvironmentObject var store: Store
    @State private var importing = false
    @State private var confirmDelete = false
    @State private var showHelp = false
    @State private var share: Wallpaper?

    var body: some View {
        NavigationStack {
            List {
                Section("Управление обоями") {
                    Button { importing = true } label: { row("Импорт .tendies", "square.and.arrow.down", .indigo, .primary) }
                    Button { store.resetCollections() } label: { row("Сбросить коллекции", "arrow.counterclockwise", .orange, .orange) }
                    Button { confirmDelete = true } label: { row("Удалить все обои", "trash", .red, .red) }
                }
                Section {
                    Button { showHelp = true } label: { row("Как применить новые обои", "questionmark.circle", .blue, .primary) }
                    Button { if !PosterBoard.open() { store.message = "Не удалось открыть PosterBoard" } } label: { row("Открыть PosterBoard", "photo.on.rectangle", .teal, .primary) }
                }
                Section("Мои обои (\(store.items.count))") {
                    if store.items.isEmpty {
                        Text("Пока пусто. Импортируйте файл .tendies").foregroundStyle(.secondary)
                    }
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 100), spacing: 12)], spacing: 12) {
                        ForEach(store.items) { w in
                            Card(w: w).contextMenu {
                                ShareLink(item: w.url) { Label("Поделиться", systemImage: "square.and.arrow.up") }
                                Button(role: .destructive) { store.delete(w) } label: { Label("Удалить", systemImage: "trash") }
                            }
                        }
                    }.listRowInsets(EdgeInsets(top: 12, leading: 12, bottom: 12, trailing: 12))
                }
            }
            .navigationTitle("Обои и постеры")
            .fileImporter(isPresented: $importing, allowedContentTypes: [.tendies, .zip, .data], allowsMultipleSelection: true) { r in
                if case .success(let urls) = r { store.importFiles(urls.filter { $0.pathExtension.lowercased() == "tendies" }) }
            }
            .alert("Удалить все обои?", isPresented: $confirmDelete) {
                Button("Удалить", role: .destructive) { store.deleteAll() }
                Button("Отмена", role: .cancel) {}
            } message: { Text("Все импортированные обои будут удалены без возможности восстановления.") }
            .alert(store.message ?? "", isPresented: Binding(get: { store.message != nil }, set: { if !$0 { store.message = nil } })) { Button("OK") {} }
            .sheet(isPresented: $showHelp) { HelpView() }
        }
    }

    func row(_ t: String, _ icon: String, _ c: Color, _ fg: Color) -> some View {
        HStack(spacing: 12) {
            Image(systemName: icon).foregroundStyle(.white).frame(width: 30, height: 30)
                .background(c, in: RoundedRectangle(cornerRadius: 7))
            Text(t).foregroundStyle(fg)
        }
    }
}

struct Card: View {
    @EnvironmentObject var store: Store
    let w: Wallpaper
    @State private var img: UIImage?
    var body: some View {
        VStack(spacing: 4) {
            ZStack {
                RoundedRectangle(cornerRadius: 14).fill(Color(white: 0.12))
                if let img { Image(uiImage: img).resizable().scaledToFill() }
                else { Image(systemName: "photo").font(.title).foregroundStyle(.secondary) }
            }
            .aspectRatio(9/19.5, contentMode: .fit)
            .clipShape(RoundedRectangle(cornerRadius: 14))
            Text(w.name).font(.caption).lineLimit(1)
            Text(ByteCountFormatter.string(fromByteCount: w.size, countStyle: .file)).font(.caption2).foregroundStyle(.secondary)
        }
        .task(id: w.url) {
            let s = store, url = store.previewURL(w), wall = w
            img = await Task.detached { s.preview(for: wall, cacheURL: url) }.value
        }
    }
}

struct HelpView: View {
    @Environment(\.dismiss) var dismiss
    var body: some View {
        VStack(spacing: 20) {
            Text("Как применить новые обои").font(.title3.bold()).padding(.top, 24)
            Text("Следуйте указаниям на схеме:").foregroundStyle(.secondary)
            HStack(spacing: 16) {
                tile(.red, "xmark", "Не сворачивайте")
                tile(.green, "checkmark", "Смахните карточку")
            }
            Text("1. Импортируйте файл .tendies\n2. Откройте PosterBoard\n3. Закройте его, смахнув карточку в переключателе приложений\n4. Зажмите экран блокировки и выберите обои").font(.callout).frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal)
            Spacer()
            Button { PosterBoard.open(); dismiss() } label: {
                Text("Открыть PosterBoard").frame(maxWidth: .infinity).padding()
                    .background(.blue, in: RoundedRectangle(cornerRadius: 14)).foregroundStyle(.white)
            }.padding()
        }.presentationDetents([.large]).preferredColorScheme(.dark)
    }
    func tile(_ c: Color, _ s: String, _ t: String) -> some View {
        VStack {
            RoundedRectangle(cornerRadius: 18).fill(LinearGradient(colors: [.blue, .cyan], startPoint: .top, endPoint: .bottom))
                .frame(width: 110, height: 170)
                .overlay(Image(systemName: s).font(.title2.bold()).foregroundStyle(.white).padding(10).background(c, in: Circle()))
            Text(t).font(.caption).foregroundStyle(c)
        }
    }
}
