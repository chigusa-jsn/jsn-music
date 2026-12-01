package com.chigusa.jsnmusic;

import io.netty.buffer.ByteBuf;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** 曲が流れる範囲（箱）。dim はディメンションのID、track は曲のID（jsn_music:xxx） */
public record Area(String name, String dim, int x1, int y1, int z1, int x2, int y2, int z2, String track) {

    public static final StreamCodec<ByteBuf, Area> CODEC = new StreamCodec<>() {
        @Override
        public Area decode(ByteBuf b) {
            return new Area(ByteBufCodecs.STRING_UTF8.decode(b), ByteBufCodecs.STRING_UTF8.decode(b),
                    ByteBufCodecs.VAR_INT.decode(b), ByteBufCodecs.VAR_INT.decode(b), ByteBufCodecs.VAR_INT.decode(b),
                    ByteBufCodecs.VAR_INT.decode(b), ByteBufCodecs.VAR_INT.decode(b), ByteBufCodecs.VAR_INT.decode(b),
                    ByteBufCodecs.STRING_UTF8.decode(b));
        }

        @Override
        public void encode(ByteBuf b, Area a) {
            ByteBufCodecs.STRING_UTF8.encode(b, a.name);
            ByteBufCodecs.STRING_UTF8.encode(b, a.dim);
            for (int v : new int[]{a.x1, a.y1, a.z1, a.x2, a.y2, a.z2}) ByteBufCodecs.VAR_INT.encode(b, v);
            ByteBufCodecs.STRING_UTF8.encode(b, a.track);
        }
    };

    public static Area of(String name, String dim, int ax, int ay, int az, int bx, int by, int bz, String track) {
        return new Area(name, dim, Math.min(ax, bx), Math.min(ay, by), Math.min(az, bz), Math.max(ax, bx), Math.max(ay, by), Math.max(az, bz), track);
    }

    public boolean contains(String d, double x, double y, double z) {
        return dim.equals(d) && x >= x1 && x < x2 + 1 && y >= y1 && y < y2 + 1 && z >= z1 && z < z2 + 1;
    }

    public long volume() {
        return (long) (x2 - x1 + 1) * (y2 - y1 + 1) * (z2 - z1 + 1);
    }

    public Area withTrack(String t) {
        return new Area(name, dim, x1, y1, z1, x2, y2, z2, t);
    }

    public CompoundTag save() {
        CompoundTag t = new CompoundTag();
        t.putString("name", name);
        t.putString("dim", dim);
        t.putIntArray("box", new int[]{x1, y1, z1, x2, y2, z2});
        t.putString("track", track);
        return t;
    }

    public static Area load(CompoundTag t) {
        int[] b = t.getIntArray("box");
        if (b.length != 6) b = new int[6];
        return new Area(t.getString("name"), t.getString("dim"), b[0], b[1], b[2], b[3], b[4], b[5], t.getString("track"));
    }
}
