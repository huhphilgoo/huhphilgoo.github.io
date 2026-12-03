// 사이트 광고 이미지용 앱 화면 원본 — VelozPad C안 (2026-12-03, macrokeyboard 저장소의 app/ 에서 돌린다).
//
// 원본: huhphilgoo.github.io/src/promo/velozpad/capture_test.dart
// (macrokeyboard 저장소 store/design/capture_test.dart 와 같은 방식 — 맥에 붙이지 않고 앱 위젯을 그대로
//  그리되 "연결됨 + 앞 앱 이름"만 가짜로 준다.) 앱 저장소에는 커밋하지 않는다.
//
//   cp <사이트>/src/promo/velozpad/capture_test.dart app/test/zz_promo_shots_test.dart
//   cd app && for l in ko en ja es; do SHOT_LANG=$l SHOT_DIR=/tmp/promo_raw SHOT_FONTS=<글꼴 폴더> \
//     flutter test test/zz_promo_shots_test.dart; done
//   cp /tmp/promo_raw/landing/*.png <사이트>/src/promo/velozpad/raw/
//   rm test/zz_promo_shots_test.dart
//
// 글꼴 폴더: ko/ 에 Apple SD Gothic Neo, ja/ 에 Hiragino Sans 각 굵기를 ttc 에서 풀어 낸 ttf.
// 결과(raw/): pad(영상 편집·Final Cut Pro) pad_ps(포토샵) pad_browser(Safari) editor(버튼 고치기 ⌘C) presets
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:macrokeyboard/l10n/app_delegates.dart';
import 'package:macrokeyboard/l10n/app_localizations.dart';
import 'package:macrokeyboard/models/connection_state.dart';
import 'package:macrokeyboard/models/pad_style.dart';
import 'package:macrokeyboard/models/profile_presets.dart';
import 'package:macrokeyboard/providers/locale_provider.dart';
import 'package:macrokeyboard/providers/pad_provider.dart';
import 'package:macrokeyboard/screens/pad_screen.dart';
import 'package:macrokeyboard/screens/settings_screen.dart';
import 'package:macrokeyboard/services/ads_service.dart';
import 'package:macrokeyboard/services/language_store.dart';
import 'package:macrokeyboard/theme/app_theme.dart';
import 'package:macrokeyboard/widgets/button_editor_sheet.dart';
import 'package:macrokeyboard/widgets/system_bars.dart';
import 'package:mk_protocol/mk_protocol.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

final lang = Platform.environment['SHOT_LANG'] ?? 'ko';
final out = Platform.environment['SHOT_DIR'] ?? '/tmp/store_raw_c';
final only = Platform.environment['SHOT_DEVS']?.split(',');
final fontDir = Platform.environment['SHOT_FONTS']!; // ko/ ja/ 아래 ttf

/// 기기: 논리 크기, 안전 영역, 배율, 안드로이드인지.
/// 안드로이드 폰은 몰입 모드(바 없음, 2026-12-03) — 좌우 카메라 컷아웃만 남는다.
final devices = <String, (Size, EdgeInsets, double, bool)>{
  'iphone': (const Size(956, 440), const EdgeInsets.fromLTRB(62, 0, 62, 21), 3, false),
  'ipad': (const Size(1376, 1032), const EdgeInsets.fromLTRB(0, 24, 0, 20), 2, false),
  'duo_inner': (const Size(951, 669), const EdgeInsets.fromLTRB(0, 0, 70, 20), 3, false),
  'duo_outer': (const Size(678, 466), const EdgeInsets.fromLTRB(0, 0, 0, 20), 3, false),
  'android_phone': (const Size(952, 426.6667), const EdgeInsets.fromLTRB(0, 0, 0, 0), 3, true),
  'android_tablet': (const Size(1280, 800), const EdgeInsets.fromLTRB(0, 24, 0, 24), 2, true),
  'landing': (const Size(844, 390), const EdgeInsets.fromLTRB(47, 0, 47, 21), 2, false),
};

/// 장면: 프리셋, 앞 앱.
const scenes = {
  'hero': ('video', ForegroundAppMessage(bundleId: 'com.apple.FinalCut', appName: 'Final Cut Pro')),
  'browser': ('browser', ForegroundAppMessage(bundleId: 'com.apple.Safari', appName: 'Safari')),
  'knob': ('dev', ForegroundAppMessage(bundleId: 'com.microsoft.VSCode', appName: 'Visual Studio Code')),
  'photo': ('photoshop', ForegroundAppMessage(bundleId: 'com.adobe.Photoshop', appName: 'Adobe Photoshop')),
};

class _F extends PadProvider {
  _F(this.p, this.fg, this.all);
  final MacroProfile p;
  final ForegroundAppMessage? fg;
  final List<MacroProfile> all;
  @override
  Future<void> init(AppLocalizations l) async {} // 저장소·연결을 건드리지 않는다
  @override
  AgentConnectionState get state => AgentConnectionState.connected;
  @override
  bool get linkKnown => true;
  @override
  MacroProfile? get activeProfile => p;
  @override
  MacroProfile? get visibleProfile => p;
  @override
  List<MacroProfile> get profiles => all;
  @override
  bool get activeProfileLocked => false;
  @override
  ForegroundAppMessage? get foregroundApp => fg;
  @override
  bool get isLinkedToForeground => fg != null;
  @override
  MacroProfile? get profileForForegroundApp => fg != null ? p : null;
  @override
  ForegroundAppMessage? get unassignedApp => null;
  @override
  ForegroundAppMessage? get adminApp => null;
  @override
  bool get isPro => false;
  @override
  PadStyle get padStyle => PadStyle.fill;
}

Future<void> loadFonts() async {
  final files = switch (lang) {
    'ko' => Directory('$fontDir/ko').listSync().whereType<File>().toList(),
    'ja' => Directory('$fontDir/ja').listSync().whereType<File>().toList(),
    _ => [File('/System/Library/Fonts/SFNS.ttf')],
  };
  // 글꼴을 지정하지 않은 글자는 테스트에서 네모로 나온다. iOS 로 그리면 iOS 글꼴 이름을 찾으므로 그 이름들까지 덮는다.
  for (final family in ['Roboto', 'FlutterTest', 'CupertinoSystemText', 'CupertinoSystemDisplay', '.SF UI Text', '.SF UI Display', '.AppleSystemUIFont']) {
    final loader = FontLoader(family);
    for (final f in files) {
      final b = f.readAsBytesSync();
      loader.addFont(Future.value(ByteData.view(b.buffer)));
    }
    await loader.load();
  }
  final root = Platform.environment['FLUTTER_ROOT']!;
  final ib = File('$root/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf').readAsBytesSync();
  await (FontLoader('MaterialIcons')..addFont(Future.value(ByteData.view(ib.buffer)))).load();
  await TestWidgetsFlutterBinding.instance.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
}

Future<void> shoot(WidgetTester tester, String dev, String name, double dpr) async {
  RenderObject node = tester.renderObject(find.byType(MaterialApp));
  while (node is! RenderRepaintBoundary) {
    node = node.parent!;
  }
  final boundary = node;
  await tester.runAsync(() async {
    final img = await boundary.toImage(pixelRatio: dpr);
    final data = await img.toByteData(format: ui.ImageByteFormat.png);
    final d = Directory('$out/$dev')..createSync(recursive: true);
    File('${d.path}/${name}_$lang.png').writeAsBytesSync(data!.buffer.asUint8List());
  });
}

/// 글꼴 이름이 비어 있는 글자(앱 바 제목·채운 버튼)는 테스트 기본 글꼴(네모)로 나온다.
/// 테마에서 이름만 채운다 — 크기·굵기·색은 앱 그대로.
ThemeData theme() {
  final t = AppTheme.build();
  const f = 'Roboto';
  ButtonStyle? fix(ButtonStyle? b) => b?.copyWith(
      textStyle: WidgetStatePropertyAll(
          (b.textStyle?.resolve({}) ?? const TextStyle()).copyWith(fontFamily: f)));
  ButtonStyle fixOr(ButtonStyle? b) => fix(b) ?? const ButtonStyle(textStyle: WidgetStatePropertyAll(TextStyle(fontFamily: f)));
  return t.copyWith(
    textTheme: t.textTheme.apply(fontFamily: f),
    primaryTextTheme: t.primaryTextTheme.apply(fontFamily: f),
    appBarTheme: t.appBarTheme.copyWith(
        titleTextStyle: (t.appBarTheme.titleTextStyle ?? const TextStyle()).copyWith(fontFamily: f)),
    filledButtonTheme: FilledButtonThemeData(style: fixOr(t.filledButtonTheme.style)),
    textButtonTheme: TextButtonThemeData(style: fixOr(t.textButtonTheme.style)),
    outlinedButtonTheme: OutlinedButtonThemeData(style: fixOr(t.outlinedButtonTheme.style)),
    elevatedButtonTheme: ElevatedButtonThemeData(style: fixOr(t.elevatedButtonTheme.style)),
  );
}

Widget app(PadProvider pad, Widget home) => MultiProvider(
      providers: [
        ChangeNotifierProvider<PadProvider>.value(value: pad),
        ChangeNotifierProvider(create: (_) => LocaleProvider()),
      ],
      child: RepaintBoundary(
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          locale: Locale(lang),
          supportedLocales: LanguageStore.supported.map(Locale.new).toList(),
          localizationsDelegates: appLocalizationsDelegates,
          theme: theme(),
          builder: (context, child) => AndroidPhoneSystemBars(child: child!),
          home: home,
        ),
      ),
    );

void main() {
  final l = AppLocalizations(lang);
  final presets = {
    'video': l.presetVideo,
    'browser': l.presetBrowser,
    'dev': l.presetDev,
    'photoshop': l.presetPhotoshop,
  };
  MacroProfile build(String key) =>
      ProfilePresets.all(l).firstWhere((p) => p.name == presets[key]).build();
  const dev = 'landing';
  final (size, pad, dpr, _) = devices[dev]!;

  void setView(WidgetTester tester) {
    SharedPreferences.setMockInitialValues({'onboarding_done': true}); // 첫 안내 화면은 건너뛴다
    AdsService.instance.bannerSpace.value = false;
    debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
    tester.view.physicalSize = Size(size.width * dpr, size.height * dpr);
    tester.view.devicePixelRatio = dpr;
    tester.view.padding = FakeViewPadding(
        left: pad.left * dpr, right: pad.right * dpr, top: pad.top * dpr, bottom: pad.bottom * dpr);
    tester.view.viewPadding = tester.view.padding;
    addTearDown(() {
      tester.view.reset();
      debugDefaultTargetPlatformOverride = null;
    });
  }

  for (final (name, scene) in [('pad', 'hero'), ('pad_ps', 'photo'), ('pad_browser', 'browser')]) {
    testWidgets(name, (tester) async {
      await loadFonts();
      setView(tester);
      final (preset, fg) = scenes[scene]!;
      final p = build(preset);
      await tester.pumpWidget(app(_F(p, fg, [p, for (final k in presets.keys) if (k != preset) build(k)]), const PadScreen()));
      await tester.pump(const Duration(milliseconds: 400));
      expect(tester.takeException(), isNull);
      await shoot(tester, dev, name, dpr);
    });
  }

  // 버튼 고치기 — 앱과 같은 바닥 시트로 띄운다. 예시는 ⌘C(⇧ 는 일본어 글꼴이 가는 화살표로 그린다).
  testWidgets('editor', (tester) async {
    await loadFonts();
    setView(tester);
    final p = build('video');
    await tester.pumpWidget(app(_F(p, scenes['hero']!.$2, [p]), const PadScreen()));
    await tester.pump(const Duration(milliseconds: 300));
    showModalBottomSheet<void>(
      context: tester.element(find.byType(PadScreen)),
      isScrollControlled: true,
      builder: (_) => ButtonEditorSheet(
        initial: MacroButtonDef(
          id: 'x',
          label: l.btnCopy,
          icon: 'copy',
          action: const HotkeyAction(keyCode: 8, modifiers: ['cmd']),
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 600));
    expect(tester.takeException(), isNull);
    await shoot(tester, dev, 'editor', dpr);
  });

  testWidgets('presets', (tester) async {
    await loadFonts();
    setView(tester);
    final p = build('video');
    await tester.pumpWidget(app(_F(p, null, [p]), const SettingsScreen()));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.tap(find.text(l.secProfiles).first);
    await tester.pump(const Duration(milliseconds: 400));
    final btn = find.text(l.startFromPreset, skipOffstage: false);
    await tester.ensureVisible(btn);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.tap(btn);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 600));
    expect(tester.takeException(), isNull);
    await shoot(tester, dev, 'presets', dpr);
  });
}
