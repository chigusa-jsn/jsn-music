package com.chigusa.jsnmusic;

import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.ArrayList;
import java.util.List;

/** 曲のエリアの保存（ワールドの data/jsn_music_areas.dat） */
public final class AreaData extends SavedData {
    public final List<Area> areas = new ArrayList<>();

    public static AreaData get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(new SavedData.Factory<>(AreaData::new, AreaData::load), "jsn_music_areas");
    }

    private static AreaData load(CompoundTag tag, HolderLookup.Provider reg) {
        AreaData d = new AreaData();
        ListTag l = tag.getList("areas", Tag.TAG_COMPOUND);
        for (int i = 0; i < l.size(); i++) d.areas.add(Area.load(l.getCompound(i)));
        return d;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider reg) {
        ListTag l = new ListTag();
        for (Area a : areas) l.add(a.save());
        tag.put("areas", l);
        return tag;
    }

    public Area find(String name) {
        for (Area a : areas) if (a.name().equalsIgnoreCase(name)) return a;
        return null;
    }
}
