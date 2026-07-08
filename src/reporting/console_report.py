"""
AlfaMachineMind — Konsol Rapor Modülü
"Makineyi şöyle anladım" raporu oluşturur.
Rich kütüphanesi ile renkli, formatlı konsol çıktısı.
"""
from typing import Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich.text import Text
from rich import box
import io
import sys

# Windows konsolunda Unicode encoding sorunlarını önle
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

console = Console(force_terminal=True)


class ConsoleReport:
    """Commissioning sonuçlarını konsola raporlar."""

    def __init__(self):
        self.tag_summary: dict = {}
        self.block_summary: dict = {}
        self.alarm_summary: dict = {}
        self.components: list[dict] = []
        self.control_chains: list[dict] = []
        self.watch_list: list[dict] = []
        self.watch_summary: dict = {}
        self.issues: list[dict] = []
        self.statistics: dict = {}

    def load_data(self, tag_summary: dict, block_summary: dict,
                  alarm_summary: dict, components: list,
                  control_chains: list, watch_list: list,
                  watch_summary: dict, issues: list,
                  statistics: dict):
        """Rapor verilerini yükler."""
        self.tag_summary = tag_summary or {}
        self.block_summary = block_summary or {}
        self.alarm_summary = alarm_summary or {}
        self.components = components or []
        self.control_chains = control_chains or []
        self.watch_list = watch_list or []
        self.watch_summary = watch_summary or {}
        self.issues = issues or []
        self.statistics = statistics or {}

    def print_full_report(self):
        """Tam raporu konsola yazdırır."""
        self._print_header()
        self._print_general_summary()
        self._print_components()
        self._print_program_blocks()
        self._print_alarms()
        self._print_control_chains()
        self._print_watch_list()
        self._print_issues()
        self._print_footer()

    def _print_header(self):
        """Rapor başlığı."""
        header = Text()
        header.append("═" * 60 + "\n", style="bold cyan")
        header.append("  AlfaMachineMind — Öğrenme Raporu\n", style="bold white")
        header.append("  Makineyi Şöyle Anladım\n", style="italic bright_white")
        header.append("═" * 60, style="bold cyan")
        console.print(header)
        console.print()

    def _print_general_summary(self):
        """Genel özet tablosu."""
        table = Table(
            title="📊 Genel Özet",
            box=box.ROUNDED,
            border_style="bright_blue",
            title_style="bold bright_blue",
        )
        table.add_column("Metrik", style="cyan", width=35)
        table.add_column("Değer", style="bold white", justify="right")

        # Tag özeti
        tag_total = self.tag_summary.get("total_tags", 0)
        tag_cats = self.tag_summary.get("categories", {})
        table.add_row("Toplam Tag Sayısı", str(tag_total))
        table.add_row("  ├─ Dijital Giriş (I)", str(tag_cats.get("input", 0)))
        table.add_row("  ├─ Dijital Çıkış (Q)", str(tag_cats.get("output", 0)))
        table.add_row("  └─ Memory / HMI (M)", str(tag_cats.get("memory", 0)))

        # Bileşen özeti
        comp_types = {}
        for comp in self.components:
            ct = comp.get("type", "unknown")
            comp_types[ct] = comp_types.get(ct, 0) + 1

        table.add_row("", "")
        table.add_row("Tespit Edilen Bileşenler", str(len(self.components)))
        for ct, count in comp_types.items():
            emoji = self._get_component_emoji(ct)
            table.add_row(f"  ├─ {emoji} {ct.title()}", str(count))

        # Alarm özeti
        table.add_row("", "")
        table.add_row("Alarm Tanımları", str(self.alarm_summary.get("total_alarms", 0)))
        for cls, count in self.alarm_summary.get("by_class", {}).items():
            table.add_row(f"  ├─ {cls}", str(count))

        # Program blokları
        table.add_row("", "")
        table.add_row("Program Blokları", str(self.block_summary.get("total_blocks", 0)))
        table.add_row("Network Sayısı", str(self.block_summary.get("total_networks", 0)))

        console.print(table)
        console.print()

    def _print_components(self):
        """Tespit edilen bileşenleri yazdırır."""
        if not self.components:
            return

        table = Table(
            title="⚡ Tespit Edilen Bileşenler",
            box=box.ROUNDED,
            border_style="bright_green",
            title_style="bold bright_green",
        )
        table.add_column("Bileşen", style="bold white", width=25)
        table.add_column("Tip", style="cyan", width=12)
        table.add_column("Açıklama", style="white", width=40)
        table.add_column("İlgili Tag'ler", style="dim", width=15)

        for comp in self.components:
            emoji = self._get_component_emoji(comp.get("type", ""))
            table.add_row(
                f"{emoji} {comp['name']}",
                comp.get("type", "").title(),
                (comp.get("description", "") or "")[:40],
                str(len(comp.get("related_tags", []))),
            )

        console.print(table)
        console.print()

    def _print_program_blocks(self):
        """Program blok hiyerarşisini yazdırır."""
        block_types = self.block_summary.get("block_types", {})
        if not block_types:
            return

        tree = Tree("🧠 Program Blok Hiyerarşisi", style="bold bright_magenta")

        for btype, bname in block_types.items():
            node = tree.add(f"[bold cyan]{btype}[/] — {bname}")

            # Bu bloğun network'lerini bul
            # (block_summary'de detay yok, sadece genel bilgi göster)

        console.print(Panel(tree, border_style="bright_magenta"))
        console.print()

    def _print_alarms(self):
        """Alarm tablosunu yazdırır."""
        total = self.alarm_summary.get("total_alarms", 0)
        if total == 0:
            return

        table = Table(
            title=f"🚨 Alarm Tanımları ({total} adet)",
            box=box.ROUNDED,
            border_style="bright_red",
            title_style="bold bright_red",
        )
        table.add_column("No", style="bold", width=6, justify="right")
        table.add_column("Sınıf", style="white", width=10)
        table.add_column("Öncelik", width=8)
        table.add_column("Trigger Tag", style="cyan", width=20)
        table.add_column("Koşul", width=8)

        by_class = self.alarm_summary.get("by_class", {})
        for cls, count in by_class.items():
            style = "red" if cls == "Error" else "yellow" if cls == "Warning" else "blue"
            table.add_row("", f"[{style}]{cls}[/]", "", "", f"{count} adet")

        console.print(table)
        console.print()

    def _print_control_chains(self):
        """Kontrol zincirlerini yazdırır."""
        if not self.control_chains:
            return

        table = Table(
            title="🔗 Kontrol Zincirleri",
            box=box.ROUNDED,
            border_style="bright_yellow",
            title_style="bold bright_yellow",
        )
        table.add_column("Blok", style="cyan", width=20)
        table.add_column("Network", style="white", width=25)
        table.add_column("Mantık", style="bright_white", width=50)

        for chain in self.control_chains:
            logic = chain.get("logic_description", "")
            if logic:
                # Uzun mantık açıklamalarını kısalt
                logic_short = logic.replace("\n", " ").strip()
                if len(logic_short) > 50:
                    logic_short = logic_short[:47] + "..."

                table.add_row(
                    chain.get("block_name", ""),
                    chain.get("network_title", ""),
                    logic_short,
                )

        console.print(table)
        console.print()

    def _print_watch_list(self):
        """Watch list'i yazdırır."""
        if not self.watch_list:
            return

        table = Table(
            title="👁️ İzleme Listesi (Watch List)",
            box=box.ROUNDED,
            border_style="bright_cyan",
            title_style="bold bright_cyan",
        )
        table.add_column("Tag", style="bold white", width=22)
        table.add_column("Adres", style="dim", width=10)
        table.add_column("Öncelik", width=10)
        table.add_column("Periyot", width=8, justify="right")
        table.add_column("Sebep", style="dim", width=40)

        for item in self.watch_list:
            priority = item.get("priority", "normal")
            if priority == "critical":
                priority_text = "[bold red]🔴 Kritik[/]"
            elif priority == "important":
                priority_text = "[bold yellow]🟡 Önemli[/]"
            else:
                priority_text = "[green]🟢 Normal[/]"

            interval = item.get("read_interval_ms", 1000)
            reason = item.get("reason", "")
            if len(reason) > 40:
                reason = reason[:37] + "..."

            table.add_row(
                item.get("tag_name", ""),
                item.get("tag_address", ""),
                priority_text,
                f"{interval}ms",
                reason,
            )

        console.print(table)
        console.print()

        # Watch list özeti
        summary = self.watch_summary
        if summary:
            by_priority = summary.get("by_priority", {})
            bw = summary.get("estimated_bandwidth_bytes_per_sec", 0)

            console.print(Panel(
                f"[bold]Toplam:[/] {summary.get('total_tags', 0)} tag | "
                f"[red]Kritik:[/] {by_priority.get('critical', 0)} | "
                f"[yellow]Önemli:[/] {by_priority.get('important', 0)} | "
                f"[green]Normal:[/] {by_priority.get('normal', 0)} | "
                f"[dim]Bant genişliği: ~{bw} byte/sn[/]",
                title="📋 Watch List Özeti",
                border_style="bright_cyan",
            ))
            console.print()

    def _print_issues(self):
        """Tespit edilen sorunları yazdırır."""
        if not self.issues:
            console.print(Panel(
                "[bold green]✅ Herhangi bir sorun veya tutarsızlık tespit edilmedi.[/]",
                border_style="green",
            ))
            console.print()
            return

        table = Table(
            title=f"⚠️ Tespit Edilen Sorunlar ({len(self.issues)} adet)",
            box=box.ROUNDED,
            border_style="bright_yellow",
            title_style="bold bright_yellow",
        )
        table.add_column("Tip", style="bold", width=15)
        table.add_column("Seviye", width=10)
        table.add_column("Açıklama", style="white", width=60)

        for issue in self.issues:
            severity = issue.get("severity", "info")
            if severity == "error":
                sev_text = "[bold red]Hata[/]"
            elif severity == "warning":
                sev_text = "[yellow]Uyarı[/]"
            else:
                sev_text = "[blue]Bilgi[/]"

            table.add_row(
                issue.get("type", ""),
                sev_text,
                issue.get("message", ""),
            )

        console.print(table)
        console.print()

    def _print_footer(self):
        """Rapor alt bilgisi."""
        footer = Text()
        footer.append("═" * 60 + "\n", style="bold cyan")
        footer.append("  ✅ Öğrenme tamamlandı. Makine bilgi modeli oluşturuldu.\n", style="bold green")
        footer.append("  📁 Veritabanı: output/machine_knowledge.db\n", style="dim")
        footer.append("  📁 JSON Model: output/knowledge_json/machine_model.json\n", style="dim")
        footer.append("═" * 60, style="bold cyan")
        console.print(footer)

    def _get_component_emoji(self, comp_type: str) -> str:
        """Bileşen tipine göre emoji döndürür."""
        emoji_map = {
            "motor": "⚡",
            "vfd": "🔧",
            "sensor": "📡",
            "valve": "🔩",
            "safety": "🛡️",
            "cylinder": "💨",
        }
        return emoji_map.get(comp_type, "📦")
