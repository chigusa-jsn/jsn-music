package com.chigusa.jsnmusic;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * /music area add 名前 半径 曲         … 今いる場所を中心に、たて・よこ・高さ ±半径 の箱
 * /music area box 名前 角1 角2 曲      … 2つの角で決める箱
 * /music area track 名前 曲 / remove 名前 / list
 * /music force プレイヤー 曲 / clear   … 強制で流す（イベント用）
 * 曲は jsn_music:xxx の xxx だけ書けばOK（ほかのMODの曲は modid:xxx）
 */
public final class MusicCommands {

    /** 入力の候補に出す曲（music.json の field.* と、エリアで使っている曲） */
    public static final String[] BUILTIN = {"field.meadow", "field.forest", "field.cherry", "field.jungle", "field.desert", "field.swamp",
            "field.snow", "field.mountain", "field.ocean", "field.mushroom", "field.cave", "field.deep_dark", "field.nether", "field.end", "title", "dungeon", "boss"};

    public static String trackId(String s) {
        return s.contains(":") ? s : JsnMusic.MODID + ":" + s;
    }

    private static final SuggestionProvider<CommandSourceStack> TRACKS = (ctx, b) -> {
        Set<String> s = new LinkedHashSet<>(java.util.List.of(BUILTIN));
        for (Area a : AreaData.get(ctx.getSource().getServer()).areas)
            s.add(a.track().startsWith(JsnMusic.MODID + ":") ? a.track().substring(JsnMusic.MODID.length() + 1) : a.track());
        return SharedSuggestionProvider.suggest(s, b);
    };
    private static final SuggestionProvider<CommandSourceStack> AREAS = (ctx, b) ->
            SharedSuggestionProvider.suggest(AreaData.get(ctx.getSource().getServer()).areas.stream().map(Area::name), b);

    static void register(RegisterCommandsEvent e) {
        CommandDispatcher<CommandSourceStack> d = e.getDispatcher();
        d.register(Commands.literal("music").requires(s -> s.hasPermission(2))
                .then(Commands.literal("area")
                        .then(Commands.literal("add").then(Commands.argument("name", StringArgumentType.string())
                                .then(Commands.argument("radius", IntegerArgumentType.integer(1, 2048))
                                        .then(Commands.argument("track", StringArgumentType.string()).suggests(TRACKS).executes(MusicCommands::addRadius)))))
                        .then(Commands.literal("box").then(Commands.argument("name", StringArgumentType.string())
                                .then(Commands.argument("from", BlockPosArgument.blockPos()).then(Commands.argument("to", BlockPosArgument.blockPos())
                                        .then(Commands.argument("track", StringArgumentType.string()).suggests(TRACKS).executes(MusicCommands::addBox))))))
                        .then(Commands.literal("track").then(Commands.argument("name", StringArgumentType.string()).suggests(AREAS)
                                .then(Commands.argument("track", StringArgumentType.string()).suggests(TRACKS).executes(MusicCommands::setTrack))))
                        .then(Commands.literal("remove").then(Commands.argument("name", StringArgumentType.string()).suggests(AREAS).executes(MusicCommands::remove)))
                        .then(Commands.literal("list").executes(MusicCommands::list)))
                .then(Commands.literal("force").then(Commands.argument("targets", EntityArgument.players())
                        .then(Commands.literal("clear").executes(c -> force(c, null)))
                        .then(Commands.argument("track", StringArgumentType.string()).suggests(TRACKS)
                                .executes(c -> force(c, StringArgumentType.getString(c, "track")))))));
    }

    private static String dim(CommandSourceStack s) {
        return s.getLevel().dimension().location().toString();
    }

    private static int put(CommandContext<CommandSourceStack> c, Area a) {
        AreaData data = AreaData.get(c.getSource().getServer());
        Area old = data.find(a.name());
        if (old != null) data.areas.remove(old);
        data.areas.add(a);
        data.setDirty();
        MusicNet.sendAll(c.getSource().getServer());
        c.getSource().sendSuccess(() -> Component.literal("§a" + (old != null ? "エリアを上書きしました: " : "エリアを作りました: ") + a.name()
                + " §7(" + a.x1() + "," + a.y1() + "," + a.z1() + ") 〜 (" + a.x2() + "," + a.y2() + "," + a.z2() + ") §f♪ " + a.track()), true);
        return 1;
    }

    private static int addRadius(CommandContext<CommandSourceStack> c) {
        BlockPos p = BlockPos.containing(c.getSource().getPosition());
        int r = IntegerArgumentType.getInteger(c, "radius");
        return put(c, Area.of(StringArgumentType.getString(c, "name"), dim(c.getSource()), p.getX() - r, p.getY() - r, p.getZ() - r,
                p.getX() + r, p.getY() + r, p.getZ() + r, trackId(StringArgumentType.getString(c, "track"))));
    }

    private static int addBox(CommandContext<CommandSourceStack> c) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        BlockPos a = BlockPosArgument.getBlockPos(c, "from"), b = BlockPosArgument.getBlockPos(c, "to");
        return put(c, Area.of(StringArgumentType.getString(c, "name"), dim(c.getSource()), a.getX(), a.getY(), a.getZ(), b.getX(), b.getY(), b.getZ(),
                trackId(StringArgumentType.getString(c, "track"))));
    }

    private static int setTrack(CommandContext<CommandSourceStack> c) {
        AreaData data = AreaData.get(c.getSource().getServer());
        Area a = data.find(StringArgumentType.getString(c, "name"));
        if (a == null) {
            c.getSource().sendFailure(Component.literal("そのエリアはありません（/music area list で確認できます）"));
            return 0;
        }
        data.areas.remove(a);
        return put(c, a.withTrack(trackId(StringArgumentType.getString(c, "track"))));
    }

    private static int remove(CommandContext<CommandSourceStack> c) {
        AreaData data = AreaData.get(c.getSource().getServer());
        Area a = data.find(StringArgumentType.getString(c, "name"));
        if (a == null) {
            c.getSource().sendFailure(Component.literal("そのエリアはありません（/music area list で確認できます）"));
            return 0;
        }
        data.areas.remove(a);
        data.setDirty();
        MusicNet.sendAll(c.getSource().getServer());
        c.getSource().sendSuccess(() -> Component.literal("§eエリアを消しました: " + a.name()), true);
        return 1;
    }

    private static int list(CommandContext<CommandSourceStack> c) {
        var areas = AreaData.get(c.getSource().getServer()).areas;
        if (areas.isEmpty()) {
            c.getSource().sendSuccess(() -> Component.literal("§7エリアはまだありません（/music area add 名前 半径 曲）"), false);
            return 0;
        }
        c.getSource().sendSuccess(() -> Component.literal("§b♪ 曲のエリア（" + areas.size() + "）"), false);
        for (Area a : areas) {
            c.getSource().sendSuccess(() -> Component.literal(" §f" + a.name() + " §7" + a.dim() + " (" + a.x1() + "," + a.y1() + "," + a.z1()
                    + ")〜(" + a.x2() + "," + a.y2() + "," + a.z2() + ") §e♪ " + a.track()), false);
        }
        return areas.size();
    }

    private static int force(CommandContext<CommandSourceStack> c, String track) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        Collection<ServerPlayer> ps = EntityArgument.getPlayers(c, "targets");
        for (ServerPlayer p : ps) MusicNet.force(p, track);
        c.getSource().sendSuccess(() -> Component.literal(track == null ? "§e強制の曲を解除しました（" + ps.size() + "人）"
                : "§a♪ " + trackId(track) + " を流します（" + ps.size() + "人）"), true);
        return ps.size();
    }

    private MusicCommands() {}
}
