"""分块（binning / blocking）误差分析，供本章各脚本共用。

相关样本 x_1, ..., x_M 的平均值误差不能直接用 sigma/sqrt(M)。把序列分成长度为 b 的块，
块平均之间的关联随 b 增大而减弱；当 b 远大于自关联时间时，块平均近似独立，
误差估计 sigma_block / sqrt(n_blocks) 随 b 趋于平台，平台值才是可信的一倍标准误。
"""
import numpy as np


def block_error(x, n_blocks=None, block_len=None):
    """固定块数或块长的一倍标准误（丢弃末尾不足一块的样本）。"""
    x = np.asarray(x, dtype=float)
    if block_len is None:
        block_len = len(x) // n_blocks
    nb = len(x) // block_len
    if nb < 2:
        raise ValueError("块数少于 2，无法估计误差")
    xb = x[: nb * block_len].reshape(nb, block_len).mean(1)
    return xb.std(ddof=1) / np.sqrt(nb)


def blocking_curve(x, min_blocks=16):
    """块长 b = 1, 2, 4, ... 时的误差估计；返回 (b, err)。
    块数少于 min_blocks 时停止，因为那时误差估计本身的涨落已经很大（相对涨落约 1/sqrt(2(nb-1))）。"""
    x = np.asarray(x, dtype=float)
    bs, errs = [], []
    b = 1
    while len(x) // b >= min_blocks:
        bs.append(b)
        errs.append(block_error(x, block_len=b))
        b *= 2
    return np.array(bs), np.array(errs)


def tau_int(x, min_blocks=16):
    """由分块平台估计积分自关联时间：tau_int ≈ (err_plateau / err_naive)^2 / 2。
    平台取最后三个块长误差的平均，只是粗略估计。"""
    b, e = blocking_curve(x, min_blocks)
    return 0.5 * (e[-3:].mean() / e[0]) ** 2
