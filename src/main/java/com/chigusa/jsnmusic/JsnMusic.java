package com.chigusa.jsnmusic;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;

/**
 * jsn-Music：フィールドの音楽。
 *  ・バニラの曲を止めて、バイオームごとのオリジナル曲を流す（割り当ては assets/jsn_music/music.json）
 *  ・運営が /music area で決めた範囲では、その曲を流す
 *  ・/music force で、特定のプレイヤーに曲を流させる（イベントやダンジョン用）
 */
@Mod(JsnMusic.MODID)
public final class JsnMusic {
    public static final String MODID = "jsn_music";

    public JsnMusic(IEventBus modBus) {
        modBus.addListener(MusicNet::register);
        NeoForge.EVENT_BUS.addListener(MusicCommands::register);
        NeoForge.EVENT_BUS.addListener(MusicNet::onLogin);
        NeoForge.EVENT_BUS.addListener(MusicNet::onChangeDim);
    }
}
