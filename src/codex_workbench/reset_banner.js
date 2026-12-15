// Executed by macOS JavaScript for Automation. No application activation or input.
ObjC.import('Cocoa');
function run(argv) {
    const app = $.NSApplication.sharedApplication;
    app.setActivationPolicy(2);
    const area = $.NSScreen.mainScreen.visibleFrame;
    const width = Math.min(416, area.size.width - 32);
    const height = 122;
    const rect = $.NSMakeRect(area.origin.x + area.size.width - width - 16,
                              area.origin.y + area.size.height - height - 16, width, height);
    const panel = $.NSPanel.alloc.initWithContentRectStyleMaskBackingDefer(rect,128,2,false);
    panel.hidesOnDeactivate = false;
    panel.ignoresMouseEvents = true;
    panel.level = 25;
    panel.hasShadow = true;
    panel.collectionBehavior = 257;
    panel.opaque = false;
    panel.backgroundColor = $.NSColor.clearColor;
    const view = panel.contentView;
    view.wantsLayer = true;
    view.layer.cornerRadius = 16;
    view.layer.backgroundColor = $.NSColor.colorWithSRGBRedGreenBlueAlpha(.09,.15,.22,.97).CGColor;
    function label(value, font, color, y, size) {
        const field = $.NSTextField.wrappingLabelWithString(value);
        field.frame = $.NSMakeRect(18, y, width - 36, size);
        field.font = font;
        field.textColor = color;
        view.addSubview(field);
    }
    label('Codex 工作台  ·  额度提醒', $.NSFont.boldSystemFontOfSize(14),
          $.NSColor.colorWithSRGBRedGreenBlueAlpha(.48,.91,.81,1),82,24);
    label(argv[0], $.NSFont.systemFontOfSize(14), $.NSColor.whiteColor, 9, 70);
    panel.orderFrontRegardless;
    const wait = seconds => $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(seconds));
    wait(.4);
    const visible = Boolean(panel.isVisible && (Number(panel.occlusionState) & 2));
    const key = Boolean(panel.isKeyWindow);
    const receipt = JSON.stringify({visible:visible, key:key}) + '\n';
    $.NSFileHandle.fileHandleWithStandardOutput.writeData($(receipt).dataUsingEncoding($.NSUTF8StringEncoding));
    if (visible && !key) wait(12);
    panel.orderOut(null);
}
