import SwiftUI
import UIKit

struct Pet: Decodable, Identifiable {
    let id: Int
    let name: String
    let kind: String
    let atlas: String
    var isDog: Bool { ["husky", "corgi", "shiba", "samoyed", "retriever", "collie"].contains(kind) }
}

struct PetCatalog: Decodable {
    let version: String
    let columns: Int
    let cellWidth: Int
    let cellHeight: Int
    let states: [String]
    let pets: [Pet]
    static let shared: PetCatalog = {
        guard let url = Bundle.main.url(forResource: "manifest", withExtension: "json", subdirectory: "Pets") else {
            fatalError("Missing Pets/manifest.json. Run tools/export_ios_assets.py before building.")
        }
        do {
            let decoder = JSONDecoder()
            decoder.keyDecodingStrategy = .convertFromSnakeCase
            return try decoder.decode(PetCatalog.self, from: Data(contentsOf: url))
        } catch { fatalError("Invalid pet catalog: \(error)") }
    }()
}

@MainActor final class PetStore: ObservableObject {
    @Published var selected: Int { didSet { UserDefaults.standard.set(selected, forKey: "pet"); interact() } }
    @Published var size: Double { didSet { UserDefaults.standard.set(size, forKey: "size") } }
    @Published var hearts: Bool { didSet { UserDefaults.standard.set(hearts, forKey: "hearts") } }
    @Published var magic: Bool { didSet { UserDefaults.standard.set(magic, forKey: "magic") } }
    @Published var action = "sit"
    @Published var actionAt = Date()
    @Published var lastInteraction = Date()
    private var lastTap: Date?
    private var lastPoint = CGPoint.zero
    var pet: Pet { PetCatalog.shared.pets[selected] }

    init() {
        let saved = UserDefaults.standard
        selected = min(23, max(0, saved.integer(forKey: "pet")))
        size = saved.object(forKey: "size") == nil ? 1 : min(1.2, max(0.8, saved.double(forKey: "size")))
        hearts = saved.object(forKey: "hearts") as? Bool ?? true
        magic = saved.object(forKey: "magic") as? Bool ?? true
    }
    func interact() { lastInteraction = Date() }
    func react(_ value: String) {
        guard value != "curl" || magic else { return }
        action = value; actionAt = Date(); lastInteraction = actionAt
    }
    func tap(_ point: CGPoint) {
        let now = Date()
        if let previous = lastTap, now.timeIntervalSince(previous) < 0.45,
           hypot(point.x-lastPoint.x, point.y-lastPoint.y) < 30 {
            react("grab"); lastTap = nil
        } else { react("swipe"); lastTap = now }
        lastPoint = point
    }
    func frame(at now: Date) -> (String, Int) {
        let elapsed = now.timeIntervalSince(actionAt)
        let duration = ["swipe": 0.52, "grab": 0.78, "curl": 1.16, "run": 0.5, "drool": 3.0][action] ?? 0
        if elapsed >= 0 && elapsed < duration {
            return (action, min(11, Int(elapsed/duration*12)))
        }
        let idle = max(0, now.timeIntervalSince(lastInteraction))
        let phase = Int(idle*3.2) % 12
        if idle > 6 { return (idle.truncatingRemainder(dividingBy: 14) > 8.5 && idle.truncatingRemainder(dividingBy: 14) < 10.4 ? "drool" : "sleep", phase) }
        return (idle > 3.3 ? "loaf" : "sit", phase)
    }
}

@MainActor final class PetImages {
    static let shared = PetImages()
    private let atlases = NSCache<NSString, UIImage>()
    private let frames = NSCache<NSString, UIImage>()
    init() { atlases.countLimit = 2; frames.countLimit = 144 }
    func image(_ pet: Pet, state: String, phase: Int) -> UIImage {
        let catalog = PetCatalog.shared
        let row = catalog.states.firstIndex(of: state) ?? 0
        let column = max(0, phase) % catalog.columns
        let key = "\(pet.id)-\(row)-\(column)" as NSString
        if let cached = frames.object(forKey: key) { return cached }
        let atlasKey = pet.atlas as NSString
        let atlas: UIImage
        if let cached = atlases.object(forKey: atlasKey) { atlas = cached }
        else {
            guard let url = Bundle.main.url(forResource: pet.atlas, withExtension: nil, subdirectory: "Pets"),
                  let loaded = UIImage(contentsOfFile: url.path) else { return UIImage() }
            atlas = loaded; atlases.setObject(loaded, forKey: atlasKey)
        }
        let rect = CGRect(x: CGFloat(column*catalog.cellWidth), y: CGFloat(row*catalog.cellHeight),
                          width: CGFloat(catalog.cellWidth), height: CGFloat(catalog.cellHeight))
        guard let cropped = atlas.cgImage?.cropping(to: rect) else { return UIImage() }
        let image = UIImage(cgImage: cropped)
        frames.setObject(image, forKey: key)
        return image
    }
}

extension Color {
    static let petPink = Color(red: 0.80, green: 0.45, blue: 0.63)
    static let petPaper = Color(red: 1, green: 0.96, blue: 0.98)
    static let petInk = Color(red: 0.32, green: 0.26, blue: 0.37)
}

struct Butterfly: View {
    let color: Color
    let phase: Double
    var body: some View {
        ZStack {
            ForEach(0..<4) { index in
                Ellipse().fill(index < 2 ? color : color.opacity(0.65))
                    .frame(width: index < 2 ? 13 : 10, height: index < 2 ? 17 : 12)
                    .offset(x: index % 2 == 0 ? -6 : 6, y: index < 2 ? -5 : 6)
            }
            Capsule().fill(.white).frame(width: 2, height: 19)
        }.scaleEffect(x: 0.4+0.6*abs(sin(phase)), y: 1)
    }
}

struct PetHero: View {
    @ObservedObject var store: PetStore
    @Environment(\.scenePhase) private var scenePhase
    @State private var drag = CGSize.zero
    private let colors: [Color] = [.pink, .cyan, .purple, .mint, .orange, .indigo]
    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0/20, paused: scenePhase != .active)) { context in
            let time = context.date.timeIntervalSinceReferenceDate
            let frame = store.frame(at: context.date)
            let elapsed = context.date.timeIntervalSince(store.actionAt)
            ZStack {
                LinearGradient(colors: [Color(red: 1, green: 0.88, blue: 0.94), Color(red: 0.85, green: 0.86, blue: 0.98)], startPoint: .topLeading, endPoint: .bottomTrailing)
                Circle().fill(Color.indigo.opacity(0.28)).frame(width: 210)
                    .blur(radius: 25).offset(y: 10)
                Circle().stroke(.white.opacity(0.65), lineWidth: 1).frame(width: 210)
                Circle().stroke(Color.cyan.opacity(0.4), lineWidth: 1).frame(width: 240)
                Image(systemName: "car.side.fill").font(.system(size: 40))
                    .foregroundStyle(Color(red: 0.42, green: 0.56, blue: 0.79))
                    .shadow(color: .indigo.opacity(0.2), radius: 9, y: 15)
                    .offset(x: -125, y: 55+sin(time*1.3)*5)
                Image(systemName: "airplane").font(.system(size: 32)).rotationEffect(.degrees(-15))
                    .foregroundStyle(.white).shadow(color: .indigo.opacity(0.3), radius: 8)
                    .offset(x: 125, y: -50-sin(time*0.7)*15)
                Ellipse().fill(.white.opacity(0.6)).frame(width: 175, height: 20).offset(y: 94)
                Image(uiImage: PetImages.shared.image(store.pet, state: frame.0, phase: frame.1))
                    .interpolation(.high).resizable().scaledToFit()
                    .frame(width: 200*store.size, height: 180*store.size)
                    .offset(x: drag.width, y: 8+drag.height-(frame.0 == "grab" ? sin(Double(frame.1)/11*Double.pi)*26 : 0))
                if store.magic && store.action == "curl" && elapsed < 1.32 {
                    Ellipse().stroke(Color.cyan.opacity(0.8), lineWidth: 2)
                        .frame(width: 210, height: 66).offset(y: 74)
                    ForEach(0..<6) { index in
                        let angle = elapsed*4+Double(index)*Double.pi/3
                        Butterfly(color: colors[index], phase: time*11+Double(index))
                            .offset(x: cos(angle)*122, y: sin(angle)*77)
                            .shadow(color: colors[index], radius: 9)
                    }
                }
                if store.hearts && ["swipe", "grab"].contains(store.action) && elapsed < 0.65 {
                    Image(systemName: "heart.fill").font(.system(size: 22)).foregroundStyle(Color.petPink)
                        .offset(x: 58, y: -55-elapsed*45).opacity(max(0, 1-elapsed/0.65))
                }
                VStack {
                    HStack {
                        Label("粉色星云 · 深蓝梦境", systemImage: "sparkles").font(.caption2)
                        Spacer()
                        Text(store.pet.name).font(.caption.bold())
                    }.foregroundStyle(Color.petInk.opacity(0.65))
                    Spacer()
                    Text("点一下拍爪 · 点两下扑抓 · 轻轻滑动变团")
                        .font(.caption2).foregroundStyle(Color.petInk.opacity(0.65))
                }.padding(18)
            }.frame(height: 310).clipShape(RoundedRectangle(cornerRadius: 26))
                .contentShape(Rectangle())
                .gesture(SpatialTapGesture().onEnded { store.tap($0.location) })
                .simultaneousGesture(DragGesture(minimumDistance: 8)
                    .onChanged { value in
                        drag = CGSize(width: min(80, max(-80, value.translation.width)), height: min(35, max(-35, value.translation.height)))
                        if Date().timeIntervalSince(store.actionAt) > 0.3 { store.react("run") }
                    }.onEnded { _ in withAnimation(.spring()) { drag = .zero }; store.react("curl") })
        }
    }
}

struct ScrollPosition: PreferenceKey {
    static var defaultValue: CGFloat = 0
    static func reduce(value: inout CGFloat, nextValue: () -> CGFloat) { value = nextValue() }
}

struct ContentView: View {
    @StateObject private var store = PetStore()
    @State private var filter = 0
    @State private var previousOffset: CGFloat?
    private let columns = [GridItem(.adaptive(minimum: 80), spacing: 10)]
    private var pets: [Pet] {
        PetCatalog.shared.pets.filter { filter == 0 || $0.isDog == (filter == 2) }
    }
    var body: some View {
        NavigationStack {
            ScrollView {
                GeometryReader { proxy in
                    Color.clear.preference(key: ScrollPosition.self, value: proxy.frame(in: .named("petScroll")).minY)
                }.frame(height: 0)
                VStack(spacing: 20) {
                    PetHero(store: store)
                    HStack(spacing: 8) {
                        demoButton("拍爪", "swipe", "pawprint.fill")
                        demoButton("扑抓", "grab", "sparkles")
                        demoButton("变团", "curl", "circle.hexagongrid.fill")
                        demoButton("呼呼睡", "drool", "moon.zzz.fill")
                    }
                    settings
                    HStack {
                        VStack(alignment: .leading, spacing: 4) {
                            Text("毛茸茸伙伴").font(.headline)
                            Text("24 位伙伴，挑一位带回家").font(.caption).foregroundStyle(.secondary)
                        }
                        Spacer()
                        Picker("伙伴分类", selection: $filter) {
                            Text("全部").tag(0); Text("猫咪").tag(1); Text("狗狗").tag(2)
                        }.pickerStyle(.menu).tint(.petPink)
                    }
                    LazyVGrid(columns: columns, spacing: 10) {
                        ForEach(pets) { pet in
                            Button { store.selected = pet.id } label: {
                                VStack(spacing: 4) {
                                    Image(uiImage: PetImages.shared.image(pet, state: "sit", phase: 0))
                                        .resizable().scaledToFit().frame(height: 63)
                                    Text(pet.name).font(.system(size: 11, weight: .medium)).lineLimit(1)
                                }.frame(maxWidth: .infinity).padding(.vertical, 9)
                                    .foregroundStyle(Color.petInk)
                                    .background(store.selected == pet.id ? Color.petPink.opacity(0.13) : .white)
                                    .clipShape(RoundedRectangle(cornerRadius: 16))
                                    .overlay(RoundedRectangle(cornerRadius: 16).stroke(store.selected == pet.id ? Color.petPink : .clear, lineWidth: 1.5))
                            }.buttonStyle(.plain).accessibilityLabel("选择"+pet.name)
                        }
                    }
                    Text("放下手指，它会慢慢趴窝、睡着，偶尔还会流一点口水。")
                        .font(.caption).foregroundStyle(.secondary).multilineTextAlignment(.center).padding(.bottom, 20)
                }.padding(.horizontal, 18)
            }.coordinateSpace(name: "petScroll")
                .onPreferenceChange(ScrollPosition.self) { offset in
                    if let previous = previousOffset, abs(offset-previous) > 14,
                       Date().timeIntervalSince(store.actionAt) > 1.1 { store.react("curl") }
                    previousOffset = offset
                }
                .background(Color.petPaper)
                .navigationTitle("乖乖 · 萌宠诞生")
                .toolbar { ToolbarItem(placement: .navigationBarTrailing) { Text("1.0.2").font(.caption).foregroundStyle(Color.petPink) } }
                .tint(.petPink)
        }
    }
    private func demoButton(_ title: String, _ action: String, _ icon: String) -> some View {
        Button { store.react(action) } label: {
            VStack(spacing: 5) { Image(systemName: icon); Text(title).font(.caption2) }
                .frame(maxWidth: .infinity).padding(.vertical, 12)
                .foregroundStyle(Color.petPink).background(.white).clipShape(RoundedRectangle(cornerRadius: 16))
        }.buttonStyle(.plain)
    }
    private var settings: some View {
        VStack(spacing: 15) {
            Toggle("点按爱心", isOn: $store.hearts)
            Toggle("彩蝶深蓝魔法", isOn: $store.magic)
            HStack {
                Text("伙伴大小")
                Spacer()
                Picker("伙伴大小", selection: $store.size) {
                    Text("小").tag(0.8); Text("标准").tag(1.0); Text("大").tag(1.2)
                }.pickerStyle(.segmented).frame(maxWidth: 200)
            }
        }.font(.subheadline).tint(.petPink).padding(18).background(.white)
            .clipShape(RoundedRectangle(cornerRadius: 20))
    }
}

@main struct GuaiGuaiPetsApp: App {
    var body: some Scene { WindowGroup { ContentView() } }
}
