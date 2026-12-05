import SwiftUI
import UniformTypeIdentifiers
import ZIPFoundation

extension UTType { static let tendies = UTType(exportedAs: "com.iostools.tendies") }

struct Wallpaper: Identifiable, Hashable {
    let url: URL
    var id: URL { url }
    var name: String { url.deletingPathExtension().lastPathComponent }
    var size: Int64 { (try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize).map { Int64($0 ?? 0) } ?? 0 }
    var date: Date { (try? url.resourceValues(forKeys: [.creationDateKey]).creationDate ?? nil) ?? .now }
}

@MainActor final class Store: ObservableObject {
    @Published var items: [Wallpaper] = []
    @Published var message: String?
    let dir: URL = {
        let d = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("Tendies")
        try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        return d
    }()
    init() { reload() }

    func reload() {
        let urls = (try? FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)) ?? []
        items = urls.filter { $0.pathExtension.lowercased() == "tendies" }.map(Wallpaper.init).sorted { $0.date > $1.date }
    }

    func importFiles(_ urls: [URL]) {
        var ok = 0
        for src in urls {
            let access = src.startAccessingSecurityScopedResource()
            defer { if access { src.stopAccessingSecurityScopedResource() } }
            var dst = dir.appendingPathComponent(src.lastPathComponent)
            var n = 1
            while FileManager.default.fileExists(atPath: dst.path) {
                dst = dir.appendingPathComponent("\(src.deletingPathExtension().lastPathComponent) \(n).tendies"); n += 1
            }
            if (try? FileManager.default.copyItem(at: src, to: dst)) != nil { ok += 1 }
        }
        reload()
        message = "Импортировано: \(ok)"
    }

    func delete(_ w: Wallpaper) { try? FileManager.default.removeItem(at: w.url); try? FileManager.default.removeItem(at: previewURL(w)); reload() }
    func deleteAll() { try? FileManager.default.removeItem(at: dir); try? FileManager.default.removeItem(at: cache); _ = self.dir; try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true); reload(); message = "Все обои удалены" }
    func resetCollections() { try? FileManager.default.removeItem(at: cache); reload(); message = "Коллекции сброшены" }

    var cache: URL { FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0].appendingPathComponent("Previews") }
    func previewURL(_ w: Wallpaper) -> URL { cache.appendingPathComponent(w.name + ".img") }

    /// Ищет самую большую картинку внутри архива .tendies для превью.
    nonisolated func preview(for w: Wallpaper, cacheURL: URL) -> UIImage? {
        if let d = try? Data(contentsOf: cacheURL), let i = UIImage(data: d) { return i }
        guard let archive = try? Archive(url: w.url, accessMode: .read) else { return nil }
        let exts = ["png", "jpg", "jpeg", "heic"]
        let best = archive.filter { e in exts.contains((e.path as NSString).pathExtension.lowercased()) && !e.path.contains("__MACOSX") }
            .max { $0.uncompressedSize < $1.uncompressedSize }
        guard let e = best else { return nil }
        var data = Data()
        _ = try? archive.extract(e) { data.append($0) }
        guard let img = UIImage(data: data) else { return nil }
        try? FileManager.default.createDirectory(at: cacheURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: cacheURL)
        return img
    }
}

enum PosterBoard {
    /// Открывает приложение обоев (PosterBoard) через LSApplicationWorkspace.
    @discardableResult static func open() -> Bool {
        guard let cls = NSClassFromString("LSApplicationWorkspace") as? NSObject.Type,
              let ws = cls.perform(NSSelectorFromString("defaultWorkspace"))?.takeUnretainedValue() as? NSObject
        else { return false }
        let sel = NSSelectorFromString("openApplicationWithBundleID:")
        guard ws.responds(to: sel) else { return false }
        _ = ws.perform(sel, with: "com.apple.PosterBoard")
        return true
    }
}

@main struct WallpapersApp: App {
    @StateObject var store = Store()
    var body: some Scene {
        WindowGroup {
            ContentView().environmentObject(store).preferredColorScheme(.dark)
                .onOpenURL { store.importFiles([$0]) }
        }
    }
}
