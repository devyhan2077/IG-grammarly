import SwiftUI
import SafariServices

// ContentView.swift — host app UI (iOS + macOS)
// The host app is required by Apple but users interact primarily with the
// Safari extension. This screen explains how to enable it.

struct ContentView: View {
    var body: some View {
        VStack(spacing: 24) {
            Text("✏️")
                .font(.system(size: 60))

            Text("IG Grammarly")
                .font(.title.bold())

            Text("Real-time grammar checker\nfor Instagram DMs")
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)

            Divider()
                .padding(.horizontal, 40)

            VStack(alignment: .leading, spacing: 14) {
                StepRow(number: "1", text: "Open Safari and navigate to instagram.com")
                StepRow(number: "2", text: "Tap Aᴬ in the address bar → Manage Extensions")
                StepRow(number: "3", text: "Enable IG Grammarly and allow on instagram.com")
                StepRow(number: "4", text: "Tap the extension icon → enter your API key")
            }
            .padding(20)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 14))
            .padding(.horizontal, 24)

            #if os(macOS)
            Button("Open Safari Extension Settings") {
                SFSafariApplication.showPreferencesForExtension(
                    withIdentifier: "com.devyhan.ig-grammarly.Extension"
                ) { _ in }
            }
            .buttonStyle(.borderedProminent)
            #endif
        }
        .padding()
        .frame(maxWidth: 400)
    }
}

struct StepRow: View {
    let number: String
    let text: String

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text(number)
                .font(.caption.bold())
                .foregroundStyle(.white)
                .frame(width: 22, height: 22)
                .background(Color.accentColor, in: Circle())

            Text(text)
                .font(.subheadline)
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}

#Preview {
    ContentView()
}
