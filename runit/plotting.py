import logging
log = logging.getLogger(__name__)

try:
    import plotext as plt
except ImportError:
    plt = None

def _draw(sp, title, ylabel, x, y, color=None):
    """Draw one series on a plotext 6 subplot."""
    sp.title(title)
    marker = plt.colorize('\u2022', color) if color else '\u2022'
    sp.draw(sp.signal(x, y, marker=marker).lines())
    if len(x) > 1:
        sp.ruler('x').ticks([x[0], x[-1]])
    sp.label(ylabel, axis='y')


def plot_charts(stats, width=80, height=20):
    if plt is None:
        log.warning("plotext is not installed. Skipping plotting.")
        return
    if stats['check_times'] and stats['cpu_percent']:
        try:
            log.info("Plotting charts.")
            start = stats['check_times'][0]
            times = [(t - start).total_seconds() for t in stats['check_times']]
            cpu = stats['cpu_percent']
            from .utils import extract_memory_rss
            rss = extract_memory_rss(stats['memory_info'])
            fig = plt.figure
            fig.clear()
            fig.plot_size(width, height)
            fig.subplots(2, 1)
            _draw(fig.subplot(1, 1), "CPU % over time", "CPU %", times, cpu)
            _draw(fig.subplot(2, 1), "RSS (MB) over time", "RSS (MB)", times,
                  [r/1024/1024 for r in rss], color='cyan')
            print(fig.build().string())
        except Exception as e:
            log.warning("Could not plot chart: %s", e)
